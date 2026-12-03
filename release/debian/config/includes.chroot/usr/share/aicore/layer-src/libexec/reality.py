#!/usr/bin/env python3
"""reality.py — AI Core reality-refresh compiler (release layer).

PLAIN: the system protects itself from its own old language.
Every surface that states a system fact (what model is seated,
what tier this machine runs) derives that statement from ONE
record compiled from live state -- a seats table plus live
/health probes plus the served GGUF file's own header metadata
-- refreshed on a timer (aicore-reality.timer, 5 minutes). When
nothing is seated, the record says so honestly: no seats, the
script floor carries the machine. It never recalls a model name
from language that can age.

This is the release-layer form of the house compiler
(george-lab loops/reality.py, Zak's reality-refresh directive,
2026-12-03): same derivation core, paths driven by environment
so the same file runs in the CLI distro, both OS tracks, and a
bare checkout.

Env: AICORE_STATE (default /var/lib/aicore) -- the state dir
holding seats.json (if a seat layer is installed) and
expectations.json (the census output); the record is written
to $AICORE_STATE/reality.json.
"""
import json
import os
import re
import struct
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

STATE = Path(os.environ.get("AICORE_STATE", "/var/lib/aicore"))
SEATS_JSON = Path(os.environ.get(
    "AICORE_SEATS", STATE / "seats.json"))


def _now():
    return datetime.now().astimezone()


def _iso(dt):
    return dt.isoformat(timespec="seconds")


def _health(port):
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/health")
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status == 200
    except urllib.error.HTTPError:
        return True
    except Exception:
        return False


def _http_json(url, timeout=2.5):
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "aicore-reality"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


# --- GGUF identity: the served weights carry their own name ---
_GT = {0: ("B", 1), 1: ("b", 1), 2: ("H", 2), 3: ("h", 2),
       4: ("I", 4), 5: ("i", 4), 6: ("f", 4), 7: ("?", 1),
       10: ("Q", 8), 11: ("q", 8), 12: ("d", 8)}


def _gguf_str(f):
    n = struct.unpack("<Q", f.read(8))[0]
    if n > 1_000_000:
        raise ValueError("bad string length")
    return f.read(n).decode("utf-8", "replace")


def _gguf_val(f, t):
    if t == 8:
        return _gguf_str(f)
    if t == 9:
        et = struct.unpack("<I", f.read(4))[0]
        n = struct.unpack("<Q", f.read(8))[0]
        if n > 100000:
            raise ValueError("bad array length")
        return [_gguf_val(f, et) for _ in range(min(n, 8))]
    fmt, size = _GT[t]
    return struct.unpack("<" + fmt, f.read(size))[0]


def _gguf_meta(path):
    out = {}
    try:
        with open(path, "rb") as f:
            if f.read(4) != b"GGUF":
                return out
            f.read(4)
            f.read(8)
            nkv = struct.unpack("<Q", f.read(8))[0]
            for _ in range(min(nkv, 64)):
                try:
                    k = _gguf_str(f)
                    t = struct.unpack("<I", f.read(4))[0]
                    v = _gguf_val(f, t)
                except Exception:
                    break
                if k in ("general.architecture",
                         "general.size_label", "general.name"):
                    out[k.split(".", 1)[1]] = v
                if "architecture" in out and "size_label" in out:
                    break
    except Exception:
        pass
    return out


def _stem(model_file):
    if not model_file:
        return ""
    stem = Path(model_file).name
    if stem.endswith(".gguf"):
        stem = stem[:-5]
    return re.sub(r"-(Q\d[\w.]*|IQ\d[\w.]*|F16|BF16|F32)$", "",
                  stem, flags=re.I)


def _family_display(arch):
    if not arch:
        return ""
    m = re.match(r"^([a-z]+)(\d)(\d)$", arch)
    if m:
        name = m.group(1)
        name = "DeepSeek" if name == "deepseek" \
            else name.capitalize()
        return f"{name}{m.group(2)}.{m.group(3)}"
    return arch


def _identity(model_file):
    stem = _stem(model_file or "")
    meta = _gguf_meta(model_file) if model_file else {}
    family = _family_display(meta.get("architecture") or "")
    size = re.sub(r"\.0B$", "B", str(meta.get("size_label") or ""))
    display = f"{family}-{size}" if family and size \
        and "." in family else stem
    return {"stem": stem, "family": family, "size": size,
            "display": display}


def compile_reality():
    ts = _iso(_now())
    seats = []
    if SEATS_JSON.exists():
        try:
            data = json.loads(SEATS_JSON.read_text())
            entries = data.get("seats", []) \
                if isinstance(data, dict) else data
        except Exception:
            entries = []
        for e in entries:
            port = e.get("port")
            if not port:
                continue
            health = _health(port)
            alias = None
            if health:
                models = _http_json(
                    f"http://127.0.0.1:{port}/v1/models")
                if models and models.get("data"):
                    alias = models["data"][0].get("id")
            ident = _identity(e.get("model_file"))
            seats.append({
                "port": port, "name": e.get("name"),
                "answering": bool(health),
                "health": "ok" if health else "down",
                "alias": alias,
                "model_file": e.get("model_file"),
                "identity": ident, "as_of": ts})
    answering = [s for s in seats if s["answering"]]
    if answering:
        top = answering[0]
        mode = "seated"
        seat_line = (f"Deep seat: {top['identity']['display']} "
                     f"on :{top['port']}, answering now.")
        self_model = (
            f"I'm {top['identity']['display']} on the deep "
            f"seat - served from "
            f"{top['identity']['stem']}.gguf on :{top['port']}.")
    else:
        mode = "script floor"
        seat_line = ("No seats installed or answering - the "
                     "script floor carries this machine.")
        self_model = ("No model seat is installed on this "
                      "machine; the script floor answers what "
                      "it can and defers the rest honestly.")
    rec = {"compiled_at": ts, "cadence_s": 300, "mode": mode,
           "seats": seats,
           "derived": {"seat_line": seat_line,
                       "self_model_text": self_model},
           "text": (f"System reality (compiled {ts} from live "
                    f"probes): mode {mode}. {seat_line}")}
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "reality.json").write_text(json.dumps(rec, indent=1))
    return rec


if __name__ == "__main__":
    rec = compile_reality()
    print(json.dumps(rec, indent=1))
