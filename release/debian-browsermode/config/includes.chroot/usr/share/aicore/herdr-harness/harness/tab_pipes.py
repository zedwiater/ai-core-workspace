#!/usr/bin/env python3
"""tab_pipes.py — the Pipes & Loops tab (spec S9.2).

PLAIN: this PC's registry cards - read live from the dashboard's own
registry.json on this machine - grouped as the registry groups them,
numbered. Type a number (or part of a name) and
the card's config pane opens in a split beside this one - explainer
first, per spec S9.3. Outside Herdr (or if the split fails) the card
prints right here instead. Read-only on the face.

Usage: tab_pipes.py [--dump]   (--dump prints the list once and exits)
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

HERE = os.path.dirname(os.path.abspath(__file__))


def listing(cards, stamp):
    out = [f"PIPES & LOOPS - {len(cards)} registry cards"]
    if stamp:
        out.append(f"Source: {stamp.get('source', '?')} "
                   f"(file as of {stamp.get('fetched_at', '?')}).")
    out.append("Type a number or part of a name to open its config pane. q quits.")
    out.append("")
    group = None
    for i, c in enumerate(cards, 1):
        if c.get("group") != group:
            group = c.get("group")
            out.append(f"[{group}]")
        out.append(f"{i:>4}  {c.get('name', '?')}")
    return "\n".join(out)


def open_config(query):
    """Open the config pane as a Herdr split; fall back to inline print."""
    pane = os.environ.get("HERDR_PANE_ID")
    herdr = os.environ.get("HERDR_BIN", "herdr")
    session = os.environ.get("AICORE_HERDR_SESSION", "aicore")
    if pane:
        cmd = (f"python3 {os.path.join(HERE, 'config_pane.py')} "
               f"{query!r}")
        try:
            r = subprocess.run(
                [herdr, "--session", session, "pane", "split",
                 "--pane", pane, "--direction", "right", "--ratio", "0.55",
                 "--cwd", os.path.expanduser("~")],
                capture_output=True, text=True, timeout=15)
            import json
            new_id = json.loads(r.stdout)["result"]["pane"]["pane_id"]
            subprocess.run([herdr, "--session", session, "pane", "run",
                            new_id, cmd], capture_output=True, text=True,
                           timeout=15)
            return f"-> opened card {query} in the pane beside this one."
        except Exception as ex:
            return f"(split failed: {ex} - printing here instead)\n" + \
                subprocess.run([sys.executable,
                                os.path.join(HERE, "config_pane.py"), query],
                               capture_output=True, text=True).stdout
    return subprocess.run([sys.executable,
                           os.path.join(HERE, "config_pane.py"), query],
                          capture_output=True, text=True).stdout


def main():
    cards, stamp = common.registry()
    print(listing(cards, stamp), flush=True)
    if "--dump" in sys.argv:
        return 0
    while True:
        try:
            q = input("\ncard> ").strip()
        except (EOFError, KeyboardInterrupt):
            return 0
        if q.lower() in ("q", "quit", "exit"):
            return 0
        if not q:
            continue
        print(open_config(q), flush=True)


if __name__ == "__main__":
    sys.exit(main())
