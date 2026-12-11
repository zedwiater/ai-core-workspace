#!/usr/bin/env python3
"""tab_gate.py — the Gate tab, IN-IMAGE build (browsermode4).

PLAIN: the Phase 7 gate lives on a reference install — its single source
of truth is that machine's gate.json, and this machine will not
invent a copy. What THIS tab shows is this machine's own gate
state: /var/lib/aicore/gate-state.json, written by the greeter from
this machine's first-boot test (each loop's firing check becomes a
condition) plus one condition that states the Phase 7 position
plainly. Read at render time; this tab never writes the file.

Usage: tab_gate.py [--dump]   (default: redraw every 30 s)
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 30


def render():
    g, stamp = common.gate_state()
    out = ["THIS MACHINE'S GATE STATE — local conditions, honestly "
           "kept", ""]
    if not g:
        out.append("No gate state readable on this machine yet.")
        out.append("The greeter writes /var/lib/aicore/gate-state.json "
                   "at first boot, from this machine's first-boot "
                   "test. Until then this tab shows nothing rather "
                   "than inventing a state.")
        return "\n".join(out)
    if stamp.get("fetched_epoch"):
        age = time.time() - stamp["fetched_epoch"]
        out.append(f"Source: {stamp.get('source', 'gate-state.json')} — "
                   f"file last written {stamp.get('fetched_at', '?')} "
                   f"({common.fmt_age(age)}). Read directly at render "
                   f"time.")
    out.append(f"Gate file updated: {g.get('updated', '?')} — "
               f"{len(g.get('conditions', []))} conditions.")
    out.append("")
    for c in g.get("conditions", []):
        out.append(f"{c.get('n', '?'):>2}. [{c.get('state', '?')}] "
                   f"{c.get('title', '?')}")
        ev = (c.get("evidence") or "").strip()
        if ev:
            out.append(f"     evidence: {ev[:180]}")
    out.append("")
    out.append("The Phase 7 gate itself (the repo-push gate) lives on "
               "a reference install and is decided there. This machine keeps "
               "only its own local conditions — the ones above.")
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
