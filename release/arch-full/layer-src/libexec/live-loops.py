#!/usr/bin/env python3
"""live-loops.py — temp loops + temp storage, live mode included (D14).

the owner's ruling (2026-12-10): the LIVE USB session is not a demo —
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
            timelapse -> ffmpeg still every interval;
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


def boot_mode():
    """live vs installed — keyed off the ACTUAL boot, never
    assumed (browsermode6, D12: browsermode4/5's setup record
    described an INSTALLED boot as a 'live overlay'; the wording
    now follows the boot mode the kernel reports)."""
    try:
        cmd = open("/proc/cmdline").read()
    except Exception:
        cmd = ""
    if "boot=live" in cmd or os.path.exists("/run/live/medium"):
        return "live"
    return "installed"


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
    if boot_mode() == "live":
        return LOOPS, "live overlay on the USB session (temp: " \
                      "gone at power-off — stated, not hidden)"
    return LOOPS, "installed system storage under " \
                  "/var/lib/aicore/live-loops (this machine's own " \
                  "disk — survives reboots)"


def camera_sources(cfg_loops):
    """The camera sources the loop records from: the owner's
    expansion additions first (dashboard Setup -> Expansion, or
    the state files it writes), then the machine's own first
    video device when one exists. Each source:
    {"name", "type": "device"|"stream", "ref"}."""
    sources = []
    try:
        with open(os.path.join(STATE, "expansions.json")) as f:
            exp = json.load(f)
    except Exception:
        exp = {}
    for p in exp.get("av_paths", []) or []:
        if p.get("kind") == "video" and p.get("ref"):
            sources.append({"name": p.get("name") or p["ref"],
                            "type": p.get("source_type", "device"),
                            "ref": p["ref"]})
    for d in exp.get("devices", []) or []:
        if d.get("kind") == "camera" and d.get("ref"):
            sources.append({"name": d.get("name") or d["ref"],
                            "type": "device", "ref": d["ref"]})
    if os.path.exists("/dev/video0") and not any(
            s["ref"] == "/dev/video0" for s in sources):
        sources.append({"name": "built-in camera (/dev/video0)",
                        "type": "device", "ref": "/dev/video0"})
    return sources


def has_capture_audio():
    try:
        r = subprocess.run(["arecord", "-l"], capture_output=True,
                           text=True, timeout=10)
        return "card " in (r.stdout or "").lower()
    except Exception:
        return False


def capture_cards():
    """Card numbers that offer a capture device, in arecord -l
    order. The audio loop tries the default PCM first, then
    each of these as plughw:<n> — card NUMBERING is not stable
    across machines or boots (browsermode6 rig finding,
    2026-12-11: on one boot card 0 was the USB camera mic and
    recording worked; on the next, card 0 was an emulated HDA
    whose capture stream only returns I/O errors, and a
    default+plughw:0-only strategy recorded nothing but
    failures while real USB mics sat at cards 1 and 2)."""
    cards = []
    try:
        r = subprocess.run(["arecord", "-l"], capture_output=True,
                           text=True, timeout=10)
        for line in (r.stdout or "").splitlines():
            line = line.strip()
            if line.startswith("card "):
                try:
                    n = int(line.split(":", 1)[0].split()[1])
                except Exception:
                    continue
                if n not in cards:
                    cards.append(n)
    except Exception:
        pass
    return cards


def main():
    cfg = load_loopconfig()
    loops = cfg.get("loops", {}) if isinstance(cfg, dict) else {}
    cam_cfg = loops.get("camera", {}) if isinstance(loops, dict) else {}
    tx_cfg = loops.get("transcription", {}) \
        if isinstance(loops, dict) else {}
    mw_cfg = loops.get("mic_watch", {}) \
        if isinstance(loops, dict) else {}
    mode = boot_mode()
    root, storage_note = storage_root()
    cam_dir = os.path.join(root, "camera")
    aud_dir = os.path.join(root, "audio")
    mw_dir = os.path.join(root, "micwatch")
    os.makedirs(cam_dir, exist_ok=True)
    os.makedirs(aud_dir, exist_ok=True)
    with open(os.path.join(LOOPS, "storage.json"), "w") as f:
        json.dump({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                   "root": root, "note": storage_note,
                   "boot_mode": mode}, f, indent=1)
    delta("live-loops-start",
          f"loops up ({mode} boot); storage: {storage_note}",
          camera_mode=cam_cfg.get("mode", "timelapse"),
          transcription_mode=tx_cfg.get("mode", "queued"),
          boot_mode=mode)
    have_mic = has_capture_audio()
    if not have_mic:
        delta("audio-skip", "no capture device (arecord -l empty) — "
                            "audio loop idle, absence recorded")
    # Expansion state is re-read EVERY cycle (browsermode6 rig
    # finding): the dashboard's add-flows promise "the loops
    # pick it up on their next cycle" — the first bm6 version
    # read sources + the mic-watch flag once at process start,
    # so a device added from the dashboard was never adopted
    # until a restart. The promise is the spec; the loop now
    # keeps it.
    n = 0
    prev_sources = None
    prev_mw = None
    while True:
        n += 1
        try:
            cfg = load_loopconfig()
            loops = cfg.get("loops", {}) if isinstance(
                cfg, dict) else {}
            cam_cfg = loops.get("camera", {}) \
                if isinstance(loops, dict) else {}
            tx_cfg = loops.get("transcription", {}) \
                if isinstance(loops, dict) else {}
            mw_cfg = loops.get("mic_watch", {}) \
                if isinstance(loops, dict) else {}
            interval = int(cam_cfg.get(
                "timelapse_interval_s", 60) or 60)
            interval = max(15, min(interval, 300))
            video_mode = cam_cfg.get("mode") == "video"
            sources = camera_sources(loops)
            mic_watch_on = mw_cfg.get("enabled") in (True, "true")
            if not sources and prev_sources != []:
                delta("camera-skip",
                      "no camera source on this machine "
                      "(no /dev/video* and no expansion "
                      "source configured) — camera loop "
                      "records the absence, invents nothing")
            if sources and prev_sources == []:
                delta("camera-source-adopted",
                      "camera source(s) now configured: " +
                      ", ".join(s["ref"] for s in sources),
                      ok=True)
            prev_sources = sources
            if mic_watch_on and prev_mw is not True:
                os.makedirs(mw_dir, exist_ok=True)
                delta("mic-watch-start",
                      "mic watch loop adopted and running "
                      "(owner-enabled); audio segments also "
                      "land in the mic-watch tree",
                      adoption=mw_cfg.get("adoption", ""))
            prev_mw = mic_watch_on
            for src in sources:
                stamp = time.strftime("%Y%m%d-%H%M%S")
                slug = "".join(c if c.isalnum() else "-"
                               for c in src["name"])[:32]
                if video_mode:
                    out = os.path.join(
                        cam_dir, f"seg-{slug}-{stamp}.mkv")
                    if src["type"] == "stream":
                        cmd = ["ffmpeg", "-nostdin", "-loglevel",
                               "error", "-i", src["ref"], "-t",
                               str(interval), "-y", out]
                    else:
                        cmd = ["ffmpeg", "-nostdin", "-loglevel",
                               "error", "-f", "v4l2", "-i",
                               src["ref"], "-t", str(interval),
                               "-y", out]
                    r = subprocess.run(cmd, capture_output=True,
                                       timeout=interval + 30)
                    ok = r.returncode == 0 and os.path.exists(out)
                    delta("camera-video",
                          f"segment {out} from {src['name']}",
                          ok=ok, source=src["ref"])
                else:
                    out = os.path.join(
                        cam_dir, f"frame-{slug}-{stamp}.jpg")
                    if src["type"] == "stream":
                        cmd = ["ffmpeg", "-nostdin", "-loglevel",
                               "error", "-i", src["ref"],
                               "-frames:v", "1", "-y", out]
                        r = subprocess.run(cmd, capture_output=True,
                                           timeout=30)
                    else:
                        r = subprocess.run(
                            ["ffmpeg", "-y", "-f", "v4l2", "-i",
                             src["ref"], "-frames:v", "1", out],
                            capture_output=True, timeout=30)
                    ok = r.returncode == 0 and os.path.exists(out)
                    delta("camera-timelapse",
                          f"frame {out} from {src['name']}",
                          ok=ok, source=src["ref"])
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
                devs = [None] + ["plughw:%d" % n
                                  for n in capture_cards()]
                for dev in devs:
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
                      f"queued for the transcription worker "
                      f"(aicore-transcribe drains the queue on "
                      f"this machine)" if ok
                      else f"arecord failed on every capture "
                           f"device tried {devs}: {err}", ok=ok)
                if ok and mic_watch_on:
                    try:
                        import shutil as _sh
                        dst = os.path.join(
                            mw_dir, os.path.basename(out))
                        _sh.copy2(out, dst)
                        delta("mic-watch-segment",
                              f"mic watch segment {dst} "
                              f"(audio loop segment, watched per "
                              f"the owner's mic-watch adoption)",
                              ok=True)
                    except Exception as e:
                        delta("mic-watch-segment",
                              f"mic watch copy failed: {e}",
                              ok=False)
            delta("heartbeat", f"live loops alive, cycle {n}",
                  storage=root)
        except Exception as e:
            delta("loop-error", f"{type(e).__name__}: {e}")
        time.sleep(interval)


if __name__ == "__main__":
    raise SystemExit(main())
