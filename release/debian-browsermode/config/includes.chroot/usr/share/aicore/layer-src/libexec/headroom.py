#!/usr/bin/env python3
"""headroom.py — install-time headroom grade -> conservative loopconfig.

Browsermode3, install-time doctrine slice (design ruling, 2026-12-09 ~02:59 ET):
the installer/greeter measures system load headroom and configures
each loop to what the machine can carry — timelapse instead of video
when video isn't supportable; queued post-transcription when live
record+transcribe isn't viable. Writes the CONSERVATIVE initial
/var/lib/aicore/loopconfig.json (ACORE deep-config home; ACORE owns
adjustability afterward — this script only writes the initial file,
and only if none exists, so later edits are never clobbered).

Probes: effective threads + RAM (same cgroup-aware method as
census.py), load1, a brief CPU timing probe, and a small disk-write
probe under the state dir. Stdlib only.
"""
import json, os, sys, time

STATE = "/var/lib/aicore"
OUT = os.path.join(STATE, "loopconfig.json")


def cpu_threads():
    logical = os.cpu_count() or 1
    eff = float(logical)
    try:
        raw = open("/sys/fs/cgroup/cpu.max").read().split()
        if raw[0] != "max":
            eff = min(eff, int(raw[0]) / int(raw[1]))
    except Exception:
        pass
    return logical, round(eff, 2)


def ram_mb():
    info = {}
    try:
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            info[k.strip()] = int(v.split()[0]) // 1024
    except Exception:
        pass
    total = info.get("MemTotal", 0)
    try:
        raw = open("/sys/fs/cgroup/memory.max").read().strip()
        if raw != "max":
            total = min(total, int(raw) // (1024 * 1024))
    except Exception:
        pass
    return total


def cpu_probe_ms():
    t0 = time.perf_counter()
    x = 0
    for i in range(2_000_000):
        x += i * i
    return round((time.perf_counter() - t0) * 1000, 1)


def disk_probe_mbps():
    path = os.path.join(STATE, ".headroom-probe.bin")
    data = b"\0" * (4 * 1024 * 1024)
    try:
        t0 = time.perf_counter()
        with open(path, "wb") as f:
            for _ in range(4):
                f.write(data)
            f.flush()
            os.fsync(f.fileno())
        dt = time.perf_counter() - t0
        return round(16.0 / max(dt, 0.01), 1)
    except Exception:
        return 0.0
    finally:
        try:
            os.unlink(path)
        except Exception:
            pass


def main():
    if os.path.exists(OUT):
        print(f"HEADROOM_SKIP loopconfig exists, not clobbered: {OUT}")
        return 0
    logical, eff = cpu_threads()
    ram = ram_mb()
    try:
        load1 = round(os.getloadavg()[0], 2)
    except Exception:
        load1 = 0.0
    probe_ms = cpu_probe_ms()
    disk_mbps = disk_probe_mbps()
    # Conservative grading: high needs real parallelism AND memory;
    # anything at laptop-rig class (4 threads / 8 GiB) grades medium;
    # below that, low. When in doubt, grade DOWN (conservative).
    if eff >= 8 and ram >= 12288 and probe_ms <= 900:
        grade = "high"
    elif eff >= 4 and ram >= 6144:
        grade = "medium"
    else:
        grade = "low"
    video_ok = grade == "high"
    live_tx_ok = grade == "high" and eff >= 8
    cfg = {
        "version": 1,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "generator": "aicore greeter headroom grade (browsermode3); "
                     "ACORE deep-config plan 2026-12-09 — initial values "
                     "only, adjustable afterward from loopback webui/CLI",
        "headroom": {
            "grade": grade,
            "logical_threads": logical,
            "effective_threads": eff,
            "ram_mb": ram,
            "load1": load1,
            "cpu_probe_ms": probe_ms,
            "disk_write_mbps": disk_mbps,
            "basis": "conservative: video only at high grade; live "
                     "transcription only at high grade with >=8 "
                     "effective threads; otherwise timelapse/queued",
        },
        "loops": {
            "camera": {"mode": "video" if video_ok else "timelapse",
                       "timelapse_interval_s": 60 if not video_ok else 10,
                       "adoption": "PENDING-ADOPTION"},
            "transcription": {"mode": "live" if live_tx_ok else "queued",
                              "drain_interval_s": 30,
                              "adoption": "PENDING-ADOPTION"},
            "mic_watch": {"enabled": False,
                          "adoption": "PENDING-ADOPTION",
                          "note": "off until the owner turns it on "
                                  "(dashboard Setup -> Expansion, or "
                                  "aicore-adjust); when on, the "
                                  "audio loop's segments also land "
                                  "in the mic-watch captures tree "
                                  "with their own delta stream"},
            "reality_refresh": {"cadence_s": 300, "adoption": "PENDING-ADOPTION"},
            "dwell": {"cadence_s": 900 if grade != "high" else 300,
                      "adoption": "PENDING-ADOPTION"},
            "rollup": {"cadence_s": 3600, "adoption": "PENDING-ADOPTION"},
            "dns_evidence": {"cadence_s": 600, "adoption": "PENDING-ADOPTION"},
            "mirror_refresh": {"cadence_s": 3600, "adoption": "PENDING-ADOPTION"},
        },
        "save_rewrite": {
            "semantic_index_rebuild_cadence_s": 86400,
            "lifeos_reexport_cadence_s": 86400,
            "backup_cadence_s": 86400,
            "delta_fold_cadence_s": 3600,
            "adoption": "PENDING-ADOPTION",
        },
        "tiers": {
            "quick_timeout_s": 10,
            "balanced_timeout_s": 40,
            "deep_timeout_s": 120,
            "floor_budget_ms": 1000,
            "adoption": "PENDING-ADOPTION",
        },
    }
    os.makedirs(STATE, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(cfg, f, indent=1)
    # --- seat sizing (browsermode4, D13 crawl order): model size is
    # searched against hardware/headroom HERE, before any indexing.
    # Candidate classes are Q4 GGUF footprints (weights + KV cache +
    # runtime, conservative); the largest class this machine can
    # carry is recorded, alongside the class actually bundled in
    # this image — the two are stated separately, never conflated.
    classes = [
        ("0.5B floor", 1024),
        ("1.5B small", 2048),
        ("3-4B balanced", 4096),
        ("7-9B deep", 10240),
    ]
    usable = max(0, ram - 2048)  # OS + desktop reserve, conservative
    viable = [name for name, need in classes if usable >= need]
    # GPU path (browsermode6, D5): conformance ran BEFORE sizing
    # (greeter stage 1b) and stated its selection; sizing records
    # it so the seat story and the driver story are one record.
    gpu_path, gpu_reason = "cpu-basic", "conformance record absent"
    try:
        conf = json.load(open(os.path.join(
            STATE, "census", "conformance.json")))
        gpu_path = conf.get("selected_gpu_path", gpu_path)
        gpu_reason = conf.get("selected_reason", gpu_reason)
    except Exception:
        pass
    seat = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "order": "model sizing BEFORE index (crawl order, the owner "
                 "2026-12-10)",
        "gpu_path": gpu_path, "gpu_path_reason": gpu_reason,
        "measured": {"effective_threads": eff, "ram_mb": ram,
                     "grade": grade, "usable_for_seat_mb": usable},
        "largest_viable_class": viable[-1] if viable else "none",
        "bundled_in_this_image": "0.5B floor (Qwen2.5-0.5B-Instruct "
                                 "Q4_K_M, /usr/share/aicore/seat)",
        "note": "The bundled seat is the floor class by design "
                "(always-seat rule: every install seats a model). "
                "On an installed system the net-puller payload mode "
                "can fetch a larger viable class; the live image "
                "carries the floor class only — stated, not hidden.",
    }
    with open(os.path.join(STATE, "seat-choice.json"), "w") as f:
        json.dump(seat, f, indent=1)
    print(f"HEADROOM_OK grade={grade} threads={eff} ram_mb={ram} "
          f"camera={cfg['loops']['camera']['mode']} "
          f"transcription={cfg['loops']['transcription']['mode']} -> {OUT}")
    print(f"SEAT_CHOICE largest_viable={seat['largest_viable_class']} "
          f"bundled=floor -> {STATE}/seat-choice.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
