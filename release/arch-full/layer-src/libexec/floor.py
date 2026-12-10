#!/usr/bin/env python3
"""aicore floor — deterministic script floor (Layer 2, never-zero).
Stdlib only. Answers predictable daily asks without any model:
  time | date | hostname | disk | uptime
Usage: floor.py ask <name>   -> one JSON line, receipt-shaped.
       floor.py battery      -> 3 timed asks, ms per ask (PROPOSED <=1000 ms, spec SS3.2).
"""
import json, shutil, socket, sys, time

def ask(name):
    if name == "time":
        return time.strftime("%Y-%m-%d %H:%M:%S %Z")
    if name == "date":
        return time.strftime("%A %Y-%m-%d")
    if name == "hostname":
        return socket.gethostname()
    if name == "disk":
        u = shutil.disk_usage("/")
        return f"/ {u.used//2**30}Gi used / {u.total//2**30}Gi total, {u.free//2**30}Gi free"
    if name == "uptime":
        with open("/proc/uptime") as f:
            s = float(f.read().split()[0])
        return f"up {int(s//3600)}h{int(s%3600//60)}m"
    return None

def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "ask":
        t0 = time.perf_counter()
        out = ask(sys.argv[2])
        ms = (time.perf_counter() - t0) * 1000
        if out is None:
            print(json.dumps({"ask": sys.argv[2], "ok": False,
                              "soft_fail": "not in the floor map; honest defer, no invention"}))
            return 0
        print(json.dumps({"ask": sys.argv[2], "ok": True, "answer": out, "ms": round(ms, 2)}))
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "battery":
        rows = []
        for name in ("time", "disk", "hostname"):
            t0 = time.perf_counter()
            out = ask(name)
            ms = (time.perf_counter() - t0) * 1000
            rows.append({"ask": name, "ok": out is not None, "answer": out,
                         "ms": round(ms, 3), "proposed_limit_ms": 1000,
                         "within_proposed": ms <= 1000})
        print(json.dumps({"battery": rows,
                          "note": "limit is PROPOSED (spec SS3.2), owner red pen pending"}, indent=1))
        return 0
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
