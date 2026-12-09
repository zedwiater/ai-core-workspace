#!/usr/bin/env python3
"""first-boot-test.py — install-time firing test (browsermode3).

Install-time doctrine (Zak, 2026-12-09): the system is TESTED during
install/first boot — the configured loops/processes actually FIRE
and are checked to populate timely under idle flow. Results land in
/var/lib/aicore/setup-record.json (per-loop pass/fail) and a
human-readable section is appended to /var/lib/aicore/expectations.md.

Checks (each honest — a missing piece records FAIL with its reason,
never a fabricated pass):
  floor_roundtrip  floor.py ask time via the aicore-floor wrapper path
  node_roundtrip   HTTP GET http://127.0.0.1:8099/ (loopback dashboard)
  delta_write_readback  append a delta record under /var/lib/aicore/
                        and read it back byte-identical
  seat_smoke       aicore-seat answers one simple question from
                   weights; answer + timing recorded
Stdlib only. Always exits 0 — the record is the deliverable, and a
failed check must not wedge first boot.
"""
import json, os, subprocess, sys, time
import urllib.request

STATE = "/var/lib/aicore"
RECORD = os.path.join(STATE, "setup-record.json")
DELTAS = os.path.join(STATE, "deltas")


def run(cmd, timeout=120):
    t0 = time.perf_counter()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL)
        return r.returncode, (r.stdout or "") + (r.stderr or ""), \
            round((time.perf_counter() - t0) * 1000)
    except Exception as e:
        return -1, f"{type(e).__name__}: {e}", \
            round((time.perf_counter() - t0) * 1000)


def check_floor():
    rc, out, ms = run(["/usr/bin/python3", "/usr/libexec/aicore/floor.py",
                       "ask", "time"], timeout=15)
    ok = rc == 0 and '"ok": true' in out
    return {"name": "floor_roundtrip", "pass": bool(ok), "ms": ms,
            "detail": out.strip().splitlines()[-1][:300] if out.strip() else f"rc={rc}"}


def check_node():
    last = ""
    t0 = time.perf_counter()
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8099/",
                                        timeout=3) as r:
                body = r.read(200)
            ms = round((time.perf_counter() - t0) * 1000)
            return {"name": "node_roundtrip", "pass": r.status == 200,
                    "ms": ms, "detail": f"HTTP {r.status}, {len(body)}B head read"}
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            time.sleep(2)
    return {"name": "node_roundtrip", "pass": False,
            "ms": round((time.perf_counter() - t0) * 1000),
            "detail": f"dashboard did not answer on 127.0.0.1:8099 in ~60s: {last}"}


def check_delta():
    os.makedirs(DELTAS, exist_ok=True)
    path = os.path.join(DELTAS, "first-boot.jsonl")
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "kind": "first-boot-test", "source": "aicore-firstboot",
           "note": "delta/storage write+readback probe (install-time doctrine)"}
    line = json.dumps(rec)
    t0 = time.perf_counter()
    try:
        with open(path, "a") as f:
            f.write(line + "\n")
        with open(path) as f:
            tail = f.read().strip().splitlines()[-1]
        ok = tail == line
        return {"name": "delta_write_readback", "pass": bool(ok),
                "ms": round((time.perf_counter() - t0) * 1000),
                "detail": f"wrote+read back {len(line)}B at {path}"}
    except Exception as e:
        return {"name": "delta_write_readback", "pass": False,
                "ms": round((time.perf_counter() - t0) * 1000),
                "detail": f"{type(e).__name__}: {e}"}


def check_seat():
    seat = "/usr/local/bin/aicore-seat"
    if not os.path.exists(seat):
        return {"name": "seat_smoke", "pass": False, "ms": 0,
                "detail": "aicore-seat wrapper absent"}
    rc, out, ms = run([seat, "What is 2+2? Answer with just the number."],
                      timeout=300)
    answer = ""
    for ln in out.splitlines():
        if ln.startswith("SEAT_ANSWER:"):
            answer = ln.split(":", 1)[1].strip()
    ok = rc == 0 and bool(answer)
    return {"name": "seat_smoke", "pass": bool(ok), "ms": ms,
            "detail": f"answer={answer[:200]!r}" if ok else
                      f"rc={rc} out_tail={out.strip()[-300:]!r}"}


def main():
    os.makedirs(STATE, exist_ok=True)
    checks = []
    for fn in (check_floor, check_node, check_delta, check_seat):
        try:
            checks.append(fn())
        except Exception as e:
            checks.append({"name": fn.__name__, "pass": False, "ms": 0,
                           "detail": f"harness error: {type(e).__name__}: {e}"})
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "host": os.uname().nodename,
              "overall_pass": all(c["pass"] for c in checks),
              "checks": checks}
    with open(RECORD, "w") as f:
        json.dump(record, f, indent=1)
    exp = os.path.join(STATE, "expectations.md")
    try:
        with open(exp, "a") as f:
            f.write("\n## First-boot test (install-time doctrine)\n\n")
            f.write(f"- run: {record['ts']} on {record['host']}\n")
            for c in checks:
                f.write(f"- {'PASS' if c['pass'] else 'FAIL'} "
                        f"{c['name']} ({c['ms']} ms) — {c['detail']}\n")
            f.write(f"- overall: {'PASS' if record['overall_pass'] else 'FAIL'}\n")
    except Exception:
        pass
    print(f"FIRSTBOOT_RECORD {'PASS' if record['overall_pass'] else 'FAIL'} "
          f"-> {RECORD}")
    for c in checks:
        print(f"  {'PASS' if c['pass'] else 'FAIL'} {c['name']} {c['ms']}ms {c['detail']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
