#!/usr/bin/env python3
"""tab_deltas.py — the Deltas tab, PC view (spec S9.2).

PLAIN: the failure/upgrade stream as the collectors tally it —
failures and uncovered asks, classified by the joy gradient, with
the most recent entries first. This log IS the standing upgrade
backlog (the owner's rule, 2026-12-02): every failure lands as a delta.
Source: tabs.json deltas section, read directly from disk.

Usage: tab_deltas.py [--dump]   (default: redraw every 30 s)
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 30


def render():
    t = common.tabs()
    f = common.host_facts()
    out = [f"DELTAS - the failure/upgrade stream on {f['host']}", ""]
    d = (t or {}).get("deltas") or {}
    if not d:
        out.append("No deltas section readable in the collectors' state "
                   "(tabs.json) - the stream is not shown from memory.")
        return "\n".join(out)
    out.append(f"Failures total: {d.get('failures_total', '?')} - "
               f"uncovered asks total: {d.get('uncovered_total', '?')}")
    out.append(f"Collectors compiled at: {t.get('ts', '?')}")
    out.append("")
    by_class = d.get("by_class_recent") or {}
    if by_class:
        out.append("Recent failures by joy-gradient class:")
        for k, v in sorted(by_class.items(), key=lambda kv: -kv[1]):
            out.append(f"  {k:<14}{v}")
        out.append("")
    by_where = d.get("by_where") or {}
    if by_where:
        out.append("Failures by where:")
        for k, v in sorted(by_where.items(), key=lambda kv: -kv[1])[:10]:
            out.append(f"  {k:<18}{v}")
        out.append("")
    last = d.get("last") or []
    if last:
        out.append("Most recent failures:")
        for e in last[:8]:
            detail = (e.get("detail") or "").strip()
            out.append(f"  {e.get('ts', '?')} - {e.get('where', '?')} "
                       f"[{e.get('joy', '?')}]"
                       + (f" - {detail[:90]}" if detail else ""))
        out.append("")
    ulast = d.get("uncovered_last") or []
    if ulast:
        out.append("Most recent uncovered asks:")
        for e in ulast[:5]:
            if isinstance(e, dict):
                txt = e.get("ask") or e.get("text") or str(e)
                out.append(f"  {e.get('ts', '?')} - {str(txt)[:110]}")
            else:
                out.append(f"  {str(e)[:110]}")
        out.append("")
    out.append("Every failure here is a delta, and the deltas are the "
               "upgrade backlog - worked autonomously, surfaced by "
               "joy-gradient class, not by raw count alone.")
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
