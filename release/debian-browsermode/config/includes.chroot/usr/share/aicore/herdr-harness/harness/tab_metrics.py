#!/usr/bin/env python3
"""tab_metrics.py — the Metrics tab, PC view (spec S9.2).

PLAIN: usage tallies from the dashboard collectors — how much the
router, the quick actions and the dwell loops have actually been
used, with plain text bars. Source: tabs.json (usage + router
sections), read directly from disk at render time.

Usage: tab_metrics.py [--dump]   (default: redraw every 30 s)
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 30


def bar(n, top, width=28):
    if not top:
        return ""
    return "#" * max(1, round(width * n / top)) if n else ""


def tally_block(title, by, limit=14):
    if not by:
        return []
    items = sorted(by.items(), key=lambda kv: -kv[1])[:limit]
    top = items[0][1] if items else 0
    out = [title]
    for k, v in items:
        out.append(f"  {k:<24}{v:>6}  {bar(v, top)}")
    if len(by) > limit:
        out.append(f"  ... and {len(by) - limit} more")
    return out


def render():
    t = common.tabs()
    f = common.host_facts()
    out = [f"METRICS - usage tallies on this PC ({f['host']})", ""]
    if not t:
        out.append("No collector state readable (tabs.json) - nothing "
                   "to tally, and this tab will not invent numbers.")
        return "\n".join(out)
    out.append(f"Collectors compiled at: {t.get('ts', '?')}")
    out.append("")
    u = t.get("usage") or {}
    ru = u.get("router_use") or {}
    out.append(f"Router use: {ru.get('total', '?')} asks routed")
    out += tally_block("  by class:", ru.get("by") or {})
    out.append("")
    qa = u.get("quick_actions") or {}
    if isinstance(qa, dict) and qa:
        total = qa.get("total")
        out.append(f"Quick actions: {total if total is not None else '?'}")
        out += tally_block("  by action:", qa.get("by") or qa)
    out.append(f"Quick queries total: {u.get('quick_queries_total', '?')}")
    out.append(f"Dwell total: {u.get('dwell_total', '?')}")
    out.append(f"Training queue: {u.get('training_queue_lines', '?')} lines")
    out.append(f"Basis deltas: {u.get('basis_deltas', '?')}")
    out.append(f"Reminders lines: {u.get('reminders_lines', '?')}")
    out.append("")
    r = t.get("router") or {}
    if r:
        out.append(f"Router coverage: total {r.get('total', '?')} - "
                   f"coverage {r.get('coverage', '?')}")
        out += tally_block("  by route:", r.get("by_route") or {})
    out.append("")
    out.append("Tallies are the collectors' counts, rendered - this tab "
               "counts nothing itself.")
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
