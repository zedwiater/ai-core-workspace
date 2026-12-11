#!/usr/bin/env python3
"""transcribe-worker.py — the queue actually drains (browsermode6, D3).

Browsermode4/5's audio loop recorded segments and marked them
"queued" — and nothing ever transcribed them (THE BAR item 4:
"transcription loops (working, not queued-forever)"). This
worker is the drain the doctrine describes (install-time
doctrine, 2026-12-09: "post-transcribed audio in queue" when
live transcription isn't viable): on its cadence it takes every
untranscribed segment from

  - /var/lib/aicore/transcription-queue/   (explicit queue: the
    first-boot battery, dictation overflow, owner drops)
  - the live-loops audio dirs              (the audio loop's own
    segments, live overlay or persistence partition alike)

runs the offline engine (stt.py) over it, and lands BOTH a
sidecar <segment>.txt AND a transcript record in the delta
stream (deltas/transcripts.jsonl: segment, engine, ms, and the
text itself) — so a produced transcript is a receipt in the
history, not a claim. A silent segment transcribes to empty
text and the record says so (text "" with ok true is a drained
segment, not a failure).

Modes: daemon (default; cadence from loopconfig
transcription.drain_interval_s, default 30s) and --once (one
drain pass; the first-boot battery uses it). Stdlib only.
Failures land as deltas, never kill the loop.
"""
import glob, importlib.util, json, os, sys, time

STATE = "/var/lib/aicore"
QUEUE = os.path.join(STATE, "transcription-queue")
DELTAS = os.path.join(STATE, "deltas")

try:
    _spec = importlib.util.spec_from_file_location(
        "aicore_stt", "/usr/libexec/aicore/stt.py")
    _stt = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_stt)
except Exception:
    # The worker must still start (and say so in its deltas)
    # on a machine where the STT helper itself is missing.
    _stt = None


def delta(rec):
    os.makedirs(DELTAS, exist_ok=True)
    rec = dict(rec)
    rec.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    rec.setdefault("source", "aicore-transcribe")
    path = os.path.join(DELTAS, "transcripts.jsonl")
    with open(path, "a") as f:
        f.write(json.dumps(rec) + "\n")
    try:
        os.chmod(path, 0o664)
    except Exception:
        pass
    return rec


def candidate_segments():
    out = []
    out += sorted(glob.glob(os.path.join(QUEUE, "*.wav")))
    out += sorted(glob.glob(os.path.join(
        STATE, "live-loops", "**", "audio", "*.wav"),
        recursive=True))
    seen, uniq = set(), []
    for p in out:
        rp = os.path.realpath(p)
        if rp not in seen:
            seen.add(rp)
            uniq.append(p)
    return uniq


def drain_once(limit=20):
    """One pass. Returns the list of records produced."""
    recs = []
    done = 0
    for wav in candidate_segments():
        if done >= limit:
            break
        sidecar = wav + ".txt"
        if os.path.exists(sidecar):
            continue
        try:
            if time.time() - os.path.getmtime(wav) < 5:
                continue  # may still be recording
        except OSError:
            continue
        if _stt is None:
            recs.append(delta({
                "kind": "transcript-failed", "segment": wav,
                "engine": None, "ms": 0, "ok": False,
                "text": "",
                "note": "the STT helper (stt.py) is missing on "
                        "this machine — the segment stays "
                        "queued, the failure is on the record"}))
            break
        text, ms, label = _stt.transcribe(wav)
        if text is None:
            recs.append(delta({
                "kind": "transcript-failed", "segment": wav,
                "ok": False, "engine": label, "ms": ms,
                "note": "segment NOT transcribed — the reason is "
                        "the engine field; it stays queued and "
                        "will be retried"}))
            # Do not spin on a broken engine: one failure per
            # pass is the signal; the rest wait for the fix.
            break
        with open(sidecar, "w") as f:
            f.write(text + "\n")
        try:
            os.chmod(sidecar, 0o664)
        except Exception:
            pass
        recs.append(delta({
            "kind": "transcript", "segment": wav, "ok": True,
            "engine": label, "ms": ms, "text": text,
            "note": "queued segment transcribed on this machine "
                    "(offline engine); sidecar at " + sidecar}))
        done += 1
    return recs


def drain_interval():
    try:
        with open(os.path.join(STATE, "loopconfig.json")) as f:
            cfg = json.load(f)
        return max(10, int(cfg.get("loops", {}).get(
            "transcription", {}).get("drain_interval_s", 30)))
    except Exception:
        return 30


def main():
    if "--once" in sys.argv:
        recs = drain_once()
        print(f"TRANSCRIBE_ONCE drained={len(recs)}")
        for r in recs:
            print(" ", r.get("kind"), r.get("segment"),
                  (r.get("text") or "")[:80])
        return 0
    delta({"kind": "transcribe-worker-start",
           "note": "the transcription queue drain is running — "
                   "queued segments produce transcripts on this "
                   "machine, on cadence"})
    while True:
        try:
            drain_once()
        except Exception as e:
            delta({"kind": "transcribe-worker-error", "ok": False,
                   "note": f"{type(e).__name__}: {e}"})
        time.sleep(drain_interval())


if __name__ == "__main__":
    raise SystemExit(main())
