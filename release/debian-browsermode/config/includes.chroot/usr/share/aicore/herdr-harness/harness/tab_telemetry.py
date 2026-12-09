#!/usr/bin/env python3
"""tab_telemetry.py — the Telemetry tab, PC view (spec S9.2).

PLAIN: live house/system signals as the collectors last measured
them — service up/down, the seats answering or not, camera/relay
health, held-logic state, and any drift the reality record noticed.
Sources: status.json + tabs.json (reality + held sections), read
directly from disk at render time. Every block carries its own
compiled-at time, because telemetry without an age is a rumor.

Usage: tab_telemetry.py [--dump]   (default: redraw every 30 s)
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 30


def short(v, n=150):
    s = v if isinstance(v, str) else repr(v)
    return s if len(s) <= n else s[:n] + "..."


def render():
    st = common.dash_status()
    t = common.tabs()
    f = common.host_facts()
    out = [f"TELEMETRY - house/system signals on {f['host']}", ""]
    if not st and not t:
        out.append("No collector state readable (status.json / tabs.json) "
                   "- no signals to show, and none will be invented.")
        return "\n".join(out)
    if st:
        host = st.get("host")
        if isinstance(host, dict):
            host_bits = [f"load {host.get('loadavg', '?')}"]
            if host.get("mem_used_pct") is not None:
                host_bits.append(f"mem {host['mem_used_pct']}% used")
            host = ", ".join(host_bits)
        out.append(f"Status compiled at: {st.get('ts', '?')} "
                   f"(host: {host})")
        svcs = st.get("services") or {}
        if svcs:
            out.append("")
            out.append("Services:")
            for name in sorted(svcs):
                out.append(f"  {name:<38}{svcs[name]}")
        for key in ("frigate", "go2rtc", "ha", "docker"):
            v = st.get(key)
            if v:
                out.append("")
                out.append(f"{key}: {short(v, 220)}")
    r = (t or {}).get("reality") or {}
    if r:
        out.append("")
        out.append(f"Reality record: compiled {r.get('compiled_at', '?')} "
                   f"({r.get('age_s', '?')}s old at collect time)")
        for key in ("deep_seat", "quick_seat", "gateway", "dashboard",
                    "lifeos", "semindex"):
            if r.get(key) is not None:
                out.append(f"  {key}: {short(r[key])}")
        cams = r.get("cams")
        if cams is not None:
            out.append(f"  cams: {short(cams, 220)}")
        mirrors = r.get("mirrors")
        if mirrors is not None:
            out.append(f"  mirrors: {short(mirrors, 220)}")
        drift = r.get("drift")
        if drift:
            out.append(f"  DRIFT: {short(drift, 220)}")
    h = (t or {}).get("held") or {}
    if h:
        out.append("")
        out.append(f"Held logic: record {h.get('age_s', '?')}s old - "
                   f"kitchen gate: {short(h.get('kitchen_gate'), 120)}")
        out.append(f"  SOUL.md: {h.get('soul_chars', '?')} of "
                   f"{h.get('soul_limit', '?')} chars - Hermes DB: "
                   f"{h.get('hermes_db_mb', '?')} MB")
    out.append("")
    out.append("Signals are the collectors' measurements with their ages "
               "shown - this tab probes nothing itself.")
    return "\n".join(out)


def main():
    if "--dump" in sys.argv:
        print(render())
        return 0
    while True:
        try:
            print("\033[2J\033[H" + render(), flush=True)
            time.sleep(REFRESH)
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    sys.exit(main())
