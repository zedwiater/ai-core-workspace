#!/usr/bin/env python3
"""live-loops.py — temp loops + temp storage, live mode included (D14).

Zak's ruling (2026-12-10): the LIVE USB session is not a demo —
even in live mode the system crawls and sets up TEMP loops and
temp storage ON THE LIVE USB, with audio/video/timelapse capture
loops running, headroom-graded by loopconfig.json (timelapse
instead of video when the hardware can't support video).

What runs here (bounded, honest, delta-writing):
  storage   a persistence partition (label "persistence") if one
            exists; else the live overlay under
            /var/lib/aicore/live-loops — session-temp by nature,
            and the record SAYS which one it is.
  heartbeat a delta every cadence (proves the loop is alive and
            the storage path takes writes).
  camera    /dev/video0 present + loopconfig camera mode:
            timelapse -> fswebcam still every interval;
            video -> ffmpeg segments (only at high grade, which
            is the only grade loopconfig assigns video to).
            No camera -> one honest delta, no fake captures.
  audio     a capture source present (arecord -l) -> arecord
            segments; loopconfig transcription mode "queued"
            means the segments are RECORDED and queued (listed in
            the delta), never silently transcribed live.
Every capture and every skip writes a delta under
/var/lib/aicore/deltas/. Failures are recorded, never fatal.
Stdlib only.
"""
import glob, json, os, subprocess, time

STATE = "/var/lib/aicore"
LOOPS = os.path.join(STATE, "live-loops")
DELTAS = os.path.join(STATE, "deltas")


def delta(kind, note, **kw):
    os.makedirs(DELTAS, exist_ok=True)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "kind": kind, "source": "aicore-live-loops", "note": note}
    rec.update(kw)
    with open(os.path.join(DELTAS, "live-loops.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def load_loopconfig():
    try:
        with open(os.path.join(STATE, "loopconfig.json")) as f:
            return json.load(f)
    except Exception:
        return {}


def storage_root():
    for dev in glob.glob("/dev/disk/by-label/persistence"):
        mnt = os.path.join(LOOPS, "persistence")
        os.makedirs(mnt, exist_ok=True)
        r = subprocess.run(["mountpoint", "-q", mnt])
        if r.returncode != 0:
            subprocess.run(["mount", dev, mnt],
                           capture_output=True, timeout=30)
        if os.path.ismount(mnt):
            root = os.path.join(mnt, "aicore-live-loops")
            os.makedirs(root, exist_ok=True)
            return root, "persistence partition (survives reboots)"
    os.makedirs(LOOPS, exist_ok=True)
    return LOOPS, "live overlay on the USB session (temp: gone at " \
                  "power-off — stated, not hidden)"


def has_capture_audio():
    try:
        r = subprocess.run(["arecord", "-l"], capture_output=True,
                           text=True, timeout=10)
        return "card " in (r.stdout or "").lower()
    except Exception:
        return False


def main():
    cfg = load_loopconfig()
    loops = cfg.get("loops", {}) if isinstance(cfg, dict) else {}
    cam_cfg = loops.get("camera", {}) if isinstance(loops, dict) else {}
    tx_cfg = loops.get("transcription", {}) \
        if isinstance(loops, dict) else {}
    root, storage_note = storage_root()
    cam_dir = os.path.join(root, "camera")
    aud_dir = os.path.join(root, "audio")
    os.makedirs(cam_dir, exist_ok=True)
    os.makedirs(aud_dir, exist_ok=True)
    with open(os.path.join(LOOPS, "storage.json"), "w") as f:
        json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                   "root": root, "note": storage_note}, f, indent=1)
    delta("live-loops-start",
          f"temp loops up; storage: {storage_note}",
          camera_mode=cam_cfg.get("mode", "timelapse"),
          transcription_mode=tx_cfg.get("mode", "queued"))
    interval = int(cam_cfg.get("timelapse_interval_s", 60) or 60)
    interval = max(15, min(interval, 300))
    video_mode = cam_cfg.get("mode") == "video"
    have_cam = os.path.exists("/dev/video0")
    have_mic = has_capture_audio()
    if not have_cam:
        delta("camera-skip", "no /dev/video0 on this machine — "
                             "camera loop records the absence, "
                             "invents nothing")
    if not have_mic:
        delta("audio-skip", "no capture device (arecord -l empty) — "
                            "audio loop idle, absence recorded")
    n = 0
    while True:
        n += 1
        try:
            if have_cam:
                stamp = time.strftime("%Y%m%d-%H%M%S")
                if video_mode:
                    out = os.path.join(cam_dir, f"seg-{stamp}.mkv")
                    r = subprocess.run(
                        ["ffmpeg", "-nostdin", "-loglevel", "error",
                         "-f", "v4l2", "-i", "/dev/video0", "-t",
                         str(interval), "-y", out],
                        capture_output=True, timeout=interval + 30)
                    ok = r.returncode == 0 and os.path.exists(out)
                    delta("camera-video", f"segment {out}",
                          ok=ok)
                else:
                    out = os.path.join(cam_dir, f"frame-{stamp}.jpg")
                    r = subprocess.run(
                        ["fswebcam", "-d", "/dev/video0", "-r",
                         "1280x720", "--no-banner", out],
                        capture_output=True, timeout=30)
                    ok = r.returncode == 0 and os.path.exists(out)
                    delta("camera-timelapse", f"frame {out}", ok=ok)
            if have_mic:
                stamp = time.strftime("%Y%m%d-%H%M%S")
                out = os.path.join(aud_dir, f"seg-{stamp}.wav")
                # Try the default PCM, then the hardware device
                # directly (the system service has no PipeWire
                # session; the session's WirePlumber may hold the
                # default route). The failure delta carries
                # arecord's own first stderr line — build C's rig
                # run showed a bare "arecord failed" with no
                # reason, which diagnoses nothing (build D fix).
                ok, err = False, ""
                for dev in (None, "plughw:0"):
                    cmd = ["arecord", "-q", "-d",
                           str(min(interval, 60)), "-f", "cd"]
                    if dev:
                        cmd += ["-D", dev]
                    r = subprocess.run(cmd + [out],
                                       capture_output=True, timeout=90)
                    ok = r.returncode == 0 and os.path.exists(out)
                    if ok:
                        break
                    err = (r.stderr or b"").decode(
                        "utf-8", "replace").strip().splitlines()
                    err = err[0] if err else f"rc={r.returncode}"
                delta("audio-segment",
                      f"recorded {out}; transcription mode "
                      f"{tx_cfg.get('mode', 'queued')} — segment "
                      f"queued, not silently transcribed" if ok
                      else f"arecord failed on default and "
                           f"plughw:0: {err}", ok=ok)
            delta("heartbeat", f"live loops alive, cycle {n}",
                  storage=root)
        except Exception as e:
            delta("loop-error", f"{type(e).__name__}: {e}")
        time.sleep(interval)


if __name__ == "__main__":
    raise SystemExit(main())
