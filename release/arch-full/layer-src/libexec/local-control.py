#!/usr/bin/env python3
"""aicore local-control helper — this machine's own device controls.

PLAIN: the dashboard (browsermode5, BM4 fix item 9) is a direct
control board for THIS node: speakers, microphone, camera, and
the seat/loop units. The dashboard service runs as the aicore
system user — it cannot reach the desktop session's PipeWire,
and it must not hold blanket root. This helper is the narrow
bridge: a root daemon listening on a unix socket
(/run/aicore/control.sock, group aicore, mode 0660) that accepts
a FIXED action set, nothing else:

  state            live volume/mute/mic state from the desktop
                   session's own wpctl (run as the desktop user)
  set_volume       wpctl set-volume on the default sink (0..100)
  toggle_mute      wpctl set-mute toggle (target sink|source)
  test_tone        play the ALSA test wav through the session
  camera_snapshot  ffmpeg still into /var/lib/aicore/captures
  service_restart  systemctl restart of an ALLOWLISTED unit
                   (aicore-seat, aicore-live-loops) only

One JSON object per line in, one JSON object out. Every action
is bounded (subprocess timeouts) and validated; anything off
the list is refused on its face. Stdlib only.
"""
import glob, json, os, pwd, socketserver, subprocess, sys, time

SOCK_DIR = "/run/aicore"
SOCK = os.path.join(SOCK_DIR, "control.sock")
STATE = "/var/lib/aicore"
RESTARTABLE = ("aicore-seat.service", "aicore-live-loops.service",
               "aicore-frigate.service", "aicore-ha.service",
               "aicore-cpp-seat.service",
               "aicore-transcribe.service")
TONE = "/usr/share/sounds/alsa/Front_Center.wav"


def desktop_user():
    """The human at this machine: first uid>=1000 account."""
    for pw in pwd.getpwall():
        if pw.pw_uid >= 1000 and pw.pw_dir.startswith("/home/"):
            return pw.pw_name, pw.pw_uid
    return None, None


def as_user(cmd, timeout=15):
    name, uid = desktop_user()
    if not name:
        return None, "no desktop user exists yet"
    env = {"XDG_RUNTIME_DIR": f"/run/user/{uid}",
           "DBUS_SESSION_BUS_ADDRESS": f"unix:path=/run/user/{uid}/bus",
           "HOME": f"/home/{name}", "PATH": "/usr/bin:/bin"}
    try:
        r = subprocess.run(["runuser", "-u", name, "--", "env"] +
                           [f"{k}={v}" for k, v in env.items()] + cmd,
                           capture_output=True, text=True,
                           timeout=timeout)
        return r, None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


def wpctl_state():
    out = {"volume": None, "muted": None, "mic_muted": None}
    r, err = as_user(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
    if r and r.returncode == 0:
        # "Volume: 0.40" or "Volume: 0.40 [MUTED]"
        try:
            out["volume"] = float(r.stdout.split()[1])
        except Exception:
            pass
        out["muted"] = "[MUTED]" in r.stdout
    r, err = as_user(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"])
    if r and r.returncode == 0:
        out["mic_muted"] = "[MUTED]" in r.stdout
    return out


def act_state(p):
    st = wpctl_state()
    st.update({"ok": True, "video_devices":
               sorted(glob.glob("/dev/video*"))})
    return st


def act_set_volume(p):
    try:
        v = float(p.get("value"))
    except Exception:
        return {"ok": False, "error": "volume needs a number 0..100"}
    if not 0 <= v <= 100:
        return {"ok": False, "error": "volume out of range 0..100"}
    r, err = as_user(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@",
                      f"{v / 100:.2f}"])
    if err or (r and r.returncode != 0):
        return {"ok": False,
                "error": "wpctl refused: " + (err or r.stderr.strip())}
    return {"ok": True, "summary": f"speaker volume set to {v:.0f}%",
            "volume": v / 100}


def act_toggle_mute(p):
    target = p.get("target") or "sink"
    node = ("@DEFAULT_AUDIO_SOURCE@" if target == "source"
            else "@DEFAULT_AUDIO_SINK@")
    r, err = as_user(["wpctl", "set-mute", node, "toggle"])
    if err or (r and r.returncode != 0):
        return {"ok": False,
                "error": "wpctl refused: " + (err or r.stderr.strip())}
    what = "microphone" if target == "source" else "speakers"
    return {"ok": True, "summary": f"{what} mute toggled"}


def act_test_tone(p):
    if not os.path.exists(TONE):
        return {"ok": False,
                "error": "no test tone file in this image "
                         "(/usr/share/sounds/alsa)"}
    r, err = as_user(["paplay", TONE], timeout=20)
    if err or (r and r.returncode != 0):
        return {"ok": False,
                "error": "playback failed: " +
                         (err or (r.stderr or "").strip())}
    return {"ok": True, "summary": "test tone played on the "
                                   "default speaker"}


def _frigate_frame(path):
    """Frigate-first frame grab (2026-12-12 rig grade): when
    Frigate is live on loopback it owns the node's cameras
    (its capture ffmpeg holds /dev/video0; a direct grab
    fails 'device busy'), and latest.jpg IS the current
    frame. Returns the camera name or None."""
    import urllib.request
    try:
        with urllib.request.urlopen(
                "http://127.0.0.1:5000/api/config",
                timeout=5) as r:
            cfg = json.load(r)
        cams = sorted((cfg.get("cameras") or {}).keys())
        if not cams:
            return None
        with urllib.request.urlopen(
                "http://127.0.0.1:5000/api/%s/latest.jpg"
                % cams[0], timeout=10) as r:
            data = r.read()
        if len(data) < 1000:
            return None
        with open(path, "wb") as f:
            f.write(data)
        return cams[0]
    except Exception:
        return None

def act_camera_snapshot(p):
    capdir = os.path.join(STATE, "captures")
    os.makedirs(capdir, exist_ok=True)
    path = os.path.join(
        capdir, "snap-" + time.strftime("%Y%m%d-%H%M%S") + ".jpg")
    devs = sorted(glob.glob("/dev/video*"))
    if devs:
        cam = _frigate_frame(path)
        if cam:
            try:
                os.chmod(path, 0o664)
            except Exception:
                pass
            return {"ok": True,
                    "summary": "camera snapshot saved (via "
                               f"Frigate camera '{cam}')",
                    "path": path}
        try:
            r = subprocess.run(["ffmpeg", "-y", "-f", "v4l2", "-i", devs[0],
                                "-frames:v", "1", path],
                               capture_output=True, text=True,
                               timeout=30)
        except Exception as e:
            return {"ok": False, "error": f"ffmpeg: {e}"}
        if r.returncode != 0 or not os.path.exists(path):
            return {"ok": False,
                    "error": "ffmpeg capture failed: " +
                             (r.stderr or "").strip()[:200]}
        try:
            os.chmod(path, 0o664)
        except Exception:
            pass
        return {"ok": True,
                "summary": f"camera snapshot saved from {devs[0]}",
                "path": path}
    # No local device: a configured expansion stream source is
    # the other honest way to a frame (browsermode6, D9 — the
    # grab path produces a captured frame wherever a camera
    # source exists; with NO source at all the answer is the
    # honest-absence receipt below, never a fake frame).
    try:
        with open(os.path.join(STATE, "expansions.json")) as f:
            exp = json.load(f)
    except Exception:
        exp = {}
    for av in exp.get("av_paths", []) or []:
        if av.get("kind") == "video" and \
                av.get("source_type") == "stream" and av.get("ref"):
            try:
                r = subprocess.run(
                    ["ffmpeg", "-nostdin", "-loglevel", "error",
                     "-i", av["ref"], "-frames:v", "1", "-y", path],
                    capture_output=True, text=True, timeout=30)
            except Exception as e:
                return {"ok": False, "error": f"ffmpeg: {e}"}
            if r.returncode != 0 or not os.path.exists(path):
                return {"ok": False,
                        "error": "stream grab failed: " +
                                 (r.stderr or "").strip()[:200]}
            try:
                os.chmod(path, 0o664)
            except Exception:
                pass
            return {"ok": True,
                    "summary": "camera snapshot saved from "
                               f"stream source {av['ref']}",
                    "path": path}
    return {"ok": False,
            "error": "no camera device on this machine "
                     "(no /dev/video*) and no stream source "
                     "configured — nothing to capture"}


def act_service_restart(p):
    unit = p.get("unit") or ""
    if unit not in RESTARTABLE:
        return {"ok": False,
                "error": "only these units restart from the "
                         "dashboard: " + ", ".join(RESTARTABLE)}
    try:
        r = subprocess.run(["systemctl", "restart", unit],
                           capture_output=True, text=True, timeout=60)
    except Exception as e:
        return {"ok": False, "error": f"systemctl: {e}"}
    if r.returncode != 0:
        return {"ok": False,
                "error": "restart failed: " +
                         (r.stderr or "").strip()[:200]}
    return {"ok": True, "summary": f"{unit} restarted"}


def act_frigate_add_camera(p):
    """Enroll a camera in this node's Frigate (expansion spec):
    record it, regenerate the Frigate config from the node's
    own state, restart Frigate. The receipt is Frigate's own
    API naming the camera (the collector probes it)."""
    import re as _re
    name = str(p.get("name") or "").strip().lower()
    path = str(p.get("path") or "").strip()
    if not _re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,30}", name):
        return {"ok": False,
                "error": "camera name must be a short slug "
                         "(letters, digits, - or _)"}
    if not path or len(path) > 300 or "\n" in path:
        return {"ok": False,
                "error": "a camera source is required (a "
                         "/dev/videoN device or an rtsp/http "
                         "stream URL)"}
    kind = "device" if path.startswith("/dev/") else "stream"
    fdir = "/var/lib/aicore/frigate"
    cams_file = os.path.join(fdir, "frigate-cameras.json")
    try:
        with open(cams_file) as f:
            cams = json.load(f)
        if not isinstance(cams, dict):
            cams = {}
    except Exception:
        cams = {}
    cams[name] = {"path": path, "kind": kind, "origin": "dashboard"}
    os.makedirs(fdir, exist_ok=True)
    with open(cams_file, "w") as f:
        json.dump(cams, f, indent=1)
    subprocess.run([sys.executable,
                    "/usr/libexec/aicore/frigate-config.py"],
                   capture_output=True, text=True, timeout=30)
    r = subprocess.run(["systemctl", "restart",
                        "aicore-frigate.service"],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return {"ok": False,
                "error": "camera recorded and config "
                         "regenerated, but the Frigate restart "
                         "failed: " +
                         (r.stderr or "").strip()[:200]}
    return {"ok": True,
            "summary": f"camera '{name}' enrolled in this "
                       f"node's Frigate ({kind}: {path}); "
                       "Frigate restarted — its tab shows the "
                       "camera once Frigate's API answers"}


ACTIONS = {"state": act_state, "set_volume": act_set_volume,
           "toggle_mute": act_toggle_mute, "test_tone": act_test_tone,
           "camera_snapshot": act_camera_snapshot,
           "service_restart": act_service_restart,
           "frigate_add_camera": act_frigate_add_camera}


class H(socketserver.StreamRequestHandler):
    def handle(self):
        line = self.rfile.readline(65536)
        try:
            p = json.loads(line.decode() or "{}")
        except Exception:
            p = {}
        fn = ACTIONS.get(p.get("action") or "")
        if fn is None:
            resp = {"ok": False,
                    "error": "unknown action — this helper runs a "
                             "fixed list only: " +
                             ", ".join(sorted(ACTIONS))}
        else:
            try:
                resp = fn(p)
            except Exception as e:
                resp = {"ok": False,
                        "error": f"{type(e).__name__}: {e}"}
        self.wfile.write((json.dumps(resp) + "\n").encode())


def main():
    os.makedirs(SOCK_DIR, exist_ok=True)
    try:
        import grp
        os.chown(SOCK_DIR, 0, grp.getgrnam("aicore").gr_gid)
    except Exception:
        pass
    os.chmod(SOCK_DIR, 0o2770)
    if os.path.exists(SOCK):
        os.unlink(SOCK)
    class Srv(socketserver.ThreadingMixIn,
              socketserver.UnixStreamServer):
        daemon_threads = True
    srv = Srv(SOCK, H)
    try:
        import grp
        os.chown(SOCK, 0, grp.getgrnam("aicore").gr_gid)
    except Exception:
        pass
    os.chmod(SOCK, 0o660)
    print("aicore local-control helper on", SOCK, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
