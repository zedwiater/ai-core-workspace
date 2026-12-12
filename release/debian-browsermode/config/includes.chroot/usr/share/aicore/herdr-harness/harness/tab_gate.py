#!/usr/bin/env python3
"""tab_gate.py — the Gate tab, PC view (spec S9.7).

PLAIN: the Phase 7 gate's single source of truth is gate.json — and on
this machine the tab is standing in the same room as the truth: it
reads /var/lib/aicore/dashboard/gate.json directly, at render time, and
says when the file itself was last written. There is no mirror here
because there is nothing to mirror from. If the file cannot be read,
the tab says so instead of inventing a copy. This tab never writes
the file; editing runs through the dashboard's change-safety
machinery.

Usage: tab_gate.py [--dump]   (default: redraw every 30 s)
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 30


def render():
    g, stamp = common.gate_state()
    out = ["PHASE 7 GATE - this machine's own gate state", ""]
    if not g:
        out.append("No gate state readable on this PC.")
        out.append("The gate's single source of truth is "
                   "/var/lib/aicore/dashboard/gate.json on this machine; it "
                   "could not be read just now, and this tab will not "
                   "invent a copy to show instead.")
        return "\n".join(out)
    if stamp.get("fetched_epoch"):
        age = time.time() - stamp["fetched_epoch"]
        out.append(f"Source: {stamp.get('source', 'PC gate.json')} - file "
                   f"last written {stamp.get('fetched_at', '?')} "
                   f"({common.fmt_age(age)}). Read directly at render "
                   f"time; no mirror, no copy.")
    out.append(f"Gate file updated: {g.get('updated', '?')} - "
               f"{len(g.get('conditions', []))} conditions.")
    out.append("This is the PC: the gate lives here. Editing happens "
               "through the dashboard's change-safety machinery "
               "(snapshot -> ledger -> verify -> auto-revert); this tab "
               "never writes the file.")
    out.append("")
    for c in g.get("conditions", []):
        out.append(f"{c.get('n', '?'):>2}. [{c.get('state', '?')}] "
                   f"{c.get('title', '?')}")
        ev = (c.get("evidence") or "").strip()
        if ev:
            out.append(f"     evidence: {ev[:180]}")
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
