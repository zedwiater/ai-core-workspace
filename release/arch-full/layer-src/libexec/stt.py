#!/usr/bin/env python3
"""stt.py — the offline speech-to-text door (browsermode6, D1/D3).

PLAIN: browsermode5's dictation needed the owner's OpenAI key and
its transcription loop queued segments forever — no engine
shipped. Browsermode6 ships whisper.cpp + a small English model
as a staged payload (see PAYLOAD.md), so this machine transcribes
ON this machine: the Ask tab's mic button works with NO key, and
the audio loop's queued segments actually drain.

The engine config lives in /var/lib/aicore/stt.json (the greeter
writes it when the payload is present in the image). No config =
no offline engine, and every caller says so on its face instead
of pretending. The owner's frontier key remains available as the
quality upgrade for dictation — labeled when used.

transcribe(wav_path) -> (text, ms, engine_label) or
(None, ms, reason). Stdlib only.
"""
import json, os, subprocess, time

STATE = "/var/lib/aicore"
CFG = os.path.join(STATE, "stt.json")


def engine():
    try:
        with open(CFG) as f:
            cfg = json.load(f)
    except Exception:
        return None
    if os.path.exists(cfg.get("bin", "")) and \
            os.path.exists(cfg.get("model", "")):
        return cfg
    return None


def transcribe(wav_path, timeout=600):
    """Run the offline engine over one 16 kHz wav file."""
    cfg = engine()
    t0 = time.perf_counter()
    if cfg is None:
        return None, 0, "no offline speech-to-text engine is " \
                        "configured on this machine (stt.json " \
                        "absent or its payload missing)"
    label = f"offline {cfg.get('engine', 'stt')} " \
            f"({cfg.get('model_name', 'bundled model')}) — " \
            f"this machine"
    # The staged whisper-cli carries its ggml/whisper libs
    # BESIDE the binary (its build rpath points at the build
    # tree, which does not ship) — point the loader at the
    # binary's own directory. Proven isolated in the build
    # guest (browsermode6 staging).
    env = dict(os.environ)
    bindir = os.path.dirname(os.path.abspath(cfg["bin"]))
    env["LD_LIBRARY_PATH"] = bindir + os.pathsep + \
        env.get("LD_LIBRARY_PATH", "")
    try:
        r = subprocess.run(
            [cfg["bin"], "-m", cfg["model"], "-f", wav_path,
             "-t", "4", "-nt", "-np"],
            capture_output=True, text=True, timeout=timeout,
            env=env)
    except subprocess.TimeoutExpired:
        return None, round((time.perf_counter() - t0) * 1000), \
            f"the offline engine timed out after {timeout}s"
    except Exception as e:
        return None, round((time.perf_counter() - t0) * 1000), \
            f"the offline engine failed to run: {e}"
    ms = round((time.perf_counter() - t0) * 1000)
    if r.returncode != 0:
        return None, ms, "the offline engine exited rc=%d: %s" % (
            r.returncode, (r.stderr or "").strip()[-200:])
    text = " ".join((r.stdout or "").split()).strip()
    return text, ms, label


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 2:
        text, ms, label = transcribe(sys.argv[1])
        print(json.dumps({"ok": text is not None, "text": text,
                          "ms": ms, "engine": label}))
    else:
        print(json.dumps({"engine_configured": engine() is not None}))
