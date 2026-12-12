#!/usr/bin/env python3
"""tab_tiers.py — the Tiers & Seats tab, PC view (spec S9.2).

PLAIN: what tier this PC formed at its last greeter run, and the
status of every tier the census measured - read from the CLI segment's
own state files on this machine, plus the dashboard collectors' live
tiers/seats view (tabs.json) and seat lines quoted from the change
ledger — the spec S9.2 sources for this tab. Seats themselves live on
this same machine (the dashboard's seat registry is the seat truth);
this tab never writes seat state, it renders this node's state.

Usage: tab_tiers.py [--dump]   (default: redraw every 30 s)
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 30


def render():
    exp = common.expectations()
    gr = common.greeter()
    f = common.host_facts()
    out = [f"TIERS & SEATS - this PC ({f['host']}), the canonical machine", ""]
    tiers = (exp.get("expectations") or {}).get("tiers", [])
    if tiers:
        out.append(f"{'Tier':<24}Status")
        out.append(f"{'-' * 24}  {'-' * 40}")
        for t in tiers:
            out.append(f"{t.get('tier', '?'):<24}{t.get('status', '?')}")
        out.append("")
        out.append(f"Census measured at: {exp.get('ts', 'unknown')}")
    else:
        out.append("No expectations on this PC yet - run the greeter:")
        out.append("  ~/aicore-cli/ai-core-greeter")
    if gr:
        steps = gr.get("steps", {})
        bits = []
        for name in ("census", "survey"):
            if name in steps:
                bits.append(f"{name} rc={steps[name].get('rc')} "
                            f"({steps[name].get('ms')} ms)")
        if "index" in steps:
            bits.append(f"index {steps['index'].get('chunks')} chunks "
                        f"({steps['index'].get('kind')})")
        if bits:
            out.append("Greeter steps: " + " - ".join(bits))
        out.append(f"Tier formed: {gr.get('tier_formed', '?')}")
    # --- the collectors' live view: tiers + seats on THIS machine ----
    t = common.tabs()
    ctiers = t.get("tiers") or []
    seats = t.get("seats") or []
    if ctiers or seats:
        out.append("")
        out.append("- live, from the dashboard collectors "
                   f"(compiled {t.get('ts', '?')}) -")
    if ctiers:
        out.append("")
        out.append("TIERS (collectors):")
        for tr in ctiers:
            up = "up" if tr.get("up") else "DOWN"
            out.append(f"  {tr.get('name', '?'):<26}[{up}] "
                       f"port {tr.get('port', '-')}")
            purp = (tr.get("purpose") or "").strip()
            if purp:
                out.append(f"      {purp[:130]}")
    if seats:
        out.append("")
        out.append("SEATS (collectors):")
        for s in seats:
            pin = " pinned" if s.get("pinned") else ""
            out.append(f"  {s.get('name', '?'):<18} port {s.get('port', '-')} "
                       f"({s.get('kind', '?')}{pin})")
            role = (s.get("role") or "").strip()
            if role:
                out.append(f"      {role[:130]}")
    swaps = [r for r in common.changes_tail(300)
             if "seat" in str(r.get("target", "")).lower()
             or "seat" in str(r.get("summary", "")).lower()]
    if swaps:
        out.append("")
        out.append("Recent seat lines in the change ledger:")
        for r in swaps[-4:]:
            out.append(f"  {r.get('ts', '?')} - "
                       f"{str(r.get('summary') or r.get('target', ''))[:120]}")
    out.append("")
    out.append("Seats live on THIS machine - the dashboard's seat registry "
               "(conduit/seats.json) is the seat truth and swaps stay "
               "prepare-only through the dashboard. This tab is a window on "
               "this PC's measured expectations, never a seat control.")
    out.append("Threshold numbers behind these tiers are PROPOSED "
               "(spec S3, the owner's red pen), not ratified.")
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
