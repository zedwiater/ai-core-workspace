#!/usr/bin/env python3
"""model-netpull — the install-time model stage (browsermode6).

PLAIN: after the crawl reports this machine's aptitude (the
headroom grade), the install downloads the model that FITS the
machine, checks its SHA-256 against the pinned catalog, and seats
it. The bundled floor model is the fallback, not the plan: any
failure — no network, a bad hash, a low grade — seats the floor
and records why. The chain lands in
/var/lib/aicore/payload-stage/model-payload.json:
aptitude -> model chosen -> hash verified -> seated.

PRECISE: catalog tiers by headroom grade (seat-choice.json):
  high   -> Qwen2.5-3B-Instruct Q4_K_M   (2,104,932,768 B)
  medium -> Qwen2.5-1.5B-Instruct Q4_K_M (1,117,320,736 B)
  low    -> bundled floor only (no download attempted)
Mode: AICORE_PAYLOAD env > PAYLOAD_MODE in
/etc/aicore/payload-mode.conf > default net-puller. The bundled
floor is preserved beside the seat as model-floor.gguf; seating
is a symlink swap at /usr/share/aicore/seat/model.gguf, the one
path every seat surface already reads. Idempotent: a verified
cached download is re-seated without re-downloading.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

STATE = "/var/lib/aicore"
STAGE = os.path.join(STATE, "payload-stage")
MODELS = os.path.join(STATE, "models")
SEAT_DIR = "/usr/share/aicore/seat"
SEAT_MODEL = os.path.join(SEAT_DIR, "model.gguf")
FLOOR = os.path.join(SEAT_DIR, "model-floor.gguf")
RECORD = os.path.join(STAGE, "model-payload.json")
CONF = "/etc/aicore/payload-mode.conf"
HF = "https://huggingface.co/%s/resolve/main/%s"
CATALOG = {
    "high": {
        "name": "Qwen2.5-3B-Instruct Q4_K_M",
        "repo": "Qwen/Qwen2.5-3B-Instruct-GGUF",
        "file": "qwen2.5-3b-instruct-q4_k_m.gguf",
        "size": 2104932768,
        "sha256": "626b4a6678b86442240e33df819e00132d3ba7"
                  "dddfe1cdc4fbb18e0a9615c62d",
    },
    "medium": {
        "name": "Qwen2.5-1.5B-Instruct Q4_K_M",
        "repo": "Qwen/Qwen2.5-1.5B-Instruct-GGUF",
        "file": "qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "size": 1117320736,
        "sha256": "6a1a2eb6d15622bf3c96857206351ba97e1af16c"
                  "30d7a74ee38970e434e9407e",
    },
}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mode_wanted():
    env = os.environ.get("AICORE_PAYLOAD", "").strip()
    if env:
        return env
    try:
        for line in open(CONF):
            if line.startswith("PAYLOAD_MODE="):
                return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return "net-puller"


def main():
    os.makedirs(STAGE, exist_ok=True)
    os.makedirs(MODELS, exist_ok=True)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "stage": "model-netpull (install-time, after aptitude)"}
    grade, ram_mb, viable = "low", 0, ""
    try:
        choice = json.load(open(os.path.join(STATE, "seat-choice.json")))
        # seat-choice.json's aptitude block is "measured" (the
        # headroom grade); "largest_viable_class" is its model-
        # size statement. (First bm6 run misread this as a
        # "headroom" key and graded every machine low — caught
        # on the rig, 2026-12-10.)
        meas = choice.get("measured", {}) or choice.get("headroom", {})
        grade = meas.get("grade", "low")
        ram_mb = meas.get("ram_mb", 0)
        viable = choice.get("largest_viable_class", "")
    except Exception as e:
        rec["aptitude_error"] = str(e)[:120]
    rec["aptitude"] = {"grade": grade, "ram_mb": ram_mb,
                       "largest_viable_class": viable}
    mode = mode_wanted()
    rec["mode_wanted"] = mode
    # Selection follows the sizing's own viable class first
    # (it is the aptitude statement about model size), with the
    # headroom grade as the fallback signal.
    if viable.startswith("3-4B") or viable.startswith("7-9B"):
        entry = CATALOG["high"]
    elif viable.startswith("1.5B"):
        entry = CATALOG["medium"]
    elif viable:
        entry = None
    else:
        entry = CATALOG.get(grade)
    if mode != "net-puller":
        rec.update(mode="bundled", seated="floor",
                   reason="payload mode is %s (air-gap / owner "
                          "choice); bundled floor seated" % mode)
        rec["seat_choice_refreshed"] = refresh_seat_choice(
            "bundled floor (model-floor.gguf)", "model-floor.gguf",
            "bundled")
        save(rec)
        print("model-netpull: mode=%s — bundled floor seated" % mode)
        return 0
    if entry is None:
        rec.update(mode="bundled", seated="floor",
                   reason="aptitude (grade %s, largest viable %s) "
                          "maps to the floor tier; no download "
                          "attempted" % (grade, viable or "none"))
        rec["seat_choice_refreshed"] = refresh_seat_choice(
            "bundled floor (model-floor.gguf)", "model-floor.gguf",
            "bundled")
        save(rec)
        print("model-netpull: grade=%s — bundled floor seated" % grade)
        return 0
    rec["chosen"] = {k: entry[k] for k in ("name", "file", "size",
                                           "sha256")}
    rec["chosen"]["url"] = HF % (entry["repo"], entry["file"])
    dest = os.path.join(MODELS, entry["file"])
    # Space guard: never start a download the writable filesystem
    # cannot hold. On live media the overlay (archiso cowspace)
    # can be a few hundred MB; filling it breaks the session and
    # the installer itself (rev4.1 rig, 2026-12-11: the live
    # greeter's pull filled the 256M cowspace and archinstall's
    # own logger died ENOSPC before partitioning). Defer instead:
    # the record says why, the floor stays seated, and the stage
    # re-runs where space exists (installed first boot).
    free = shutil.disk_usage(MODELS).free
    need = int(entry["size"] * 1.05) + (64 << 20)
    cached_ok = (os.path.exists(dest)
                 and os.path.getsize(dest) == entry["size"])
    if not cached_ok and free < need:
        rec.update(mode="net-puller", seated="floor",
                   deferred="insufficient-space",
                   space={"free_bytes": free, "need_bytes": need},
                   reason="writable filesystem has %d bytes free, "
                          "model needs %d; download deferred to a "
                          "filesystem that can hold it (installed "
                          "first boot)" % (free, need))
        rec["seat_choice_refreshed"] = refresh_seat_choice(
            "bundled floor (model-floor.gguf)", "model-floor.gguf",
            "bundled (netpull deferred: insufficient space)")
        save(rec)
        print("model-netpull: DEFERRED - %d free < %d needed; "
              "floor seated" % (free, need))
        return 0
    try:
        if not (os.path.exists(dest)
                and os.path.getsize(dest) == entry["size"]
                and sha256_of(dest) == entry["sha256"]):
            part = dest + ".part"
            r = subprocess.run(
                ["curl", "-fL", "--retry", "3", "--retry-delay", "5",
                 "--connect-timeout", "20", "--max-time", "2400",
                 "-C", "-", "-o", part, rec["chosen"]["url"]],
                capture_output=True, text=True, timeout=2500)
            if r.returncode != 0:
                raise RuntimeError("download failed: %s"
                                   % (r.stderr or "")[-200:])
            got = sha256_of(part)
            if got != entry["sha256"] \
                    or os.path.getsize(part) != entry["size"]:
                os.unlink(part)
                raise RuntimeError("hash/size mismatch after "
                                   "download (got %s)" % got[:16])
            os.rename(part, dest)
            rec["downloaded"] = True
        else:
            rec["downloaded"] = False
            rec["cached"] = True
        rec["sha256_verified"] = True
        os.chmod(dest, 0o644)
        # Seat it: preserve the floor, swap the one model path.
        if os.path.exists(SEAT_MODEL) \
                and not os.path.islink(SEAT_MODEL) \
                and not os.path.exists(FLOOR):
            subprocess.run(["cp", "-a", SEAT_MODEL, FLOOR],
                           check=False)
        if os.path.lexists(SEAT_MODEL):
            os.unlink(SEAT_MODEL)
        os.symlink(dest, SEAT_MODEL)
        rec["seated"] = dest
        rec["mode"] = "net-puller"
        # The .cpp seat table names the model it launches.
        table_path = os.path.join(STATE, "cpp-seats", "seats.json")
        try:
            table = json.load(open(table_path))
            for seat in table.get("seats", []):
                seat["model"] = "%s (netpuller: downloaded at " \
                                "install, hash-verified)" % entry["name"]
                seat["model_source"] = "netpuller"
            json.dump(table, open(table_path, "w"), indent=1)
            rec["seat_table_updated"] = True
        except Exception as e:
            rec["seat_table_error"] = str(e)[:120]
        rec["seat_choice_refreshed"] = refresh_seat_choice(
            entry["name"], entry["file"], "netpuller", dest)
        save(rec)
        print("model-netpull: %s downloaded, hash verified, seated"
              % entry["name"])
        return 0
    except Exception as e:
        rec.update(mode="bundled(fallback)", seated="floor",
                   reason=str(e)[:240])
        rec["seat_choice_refreshed"] = refresh_seat_choice(
            "bundled floor (model-floor.gguf)", "model-floor.gguf",
            "bundled (netpull fallback)")
        save(rec)
        print("model-netpull: FALLBACK to bundled floor — %s"
              % str(e)[:160])
        return 0


def refresh_seat_choice(name, file, source, path=None):
    """Post-pull state refresh (final-revision gate 7 sub-gate,
    metal 2026-12-14): the pull is not done until the seat
    record says what is actually seated. seat-choice.json was
    written by the crawl BEFORE the pull and still described
    the bundled floor afterwards, so every surface that read
    it told the owner the seat was "bundled" while the 3B
    served. The sizing content of the record is preserved;
    the pull adds/refreshes its "seated" block. Returns True
    when the record now names the seated model."""
    p = os.path.join(STATE, "seat-choice.json")
    try:
        sc = json.load(open(p))
        if not isinstance(sc, dict):
            sc = {}
    except Exception:
        sc = {}
    sc["seated"] = {"name": name, "file": file,
                    "source": source,
                    "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    if path:
        sc["seated"]["path"] = path
    try:
        with open(p, "w") as f:
            json.dump(sc, f, indent=1)
        return True
    except Exception:
        return False


def save(rec):
    with open(RECORD, "w") as f:
        json.dump(rec, f, indent=1)


if __name__ == "__main__":
    sys.exit(main())
