#!/usr/bin/env python3
"""tab_help.py — Help & Adjust, IN-IMAGE build (browsermode4, A4).

PLAIN: the owner's browsermode3 verdict — the Herdr window carried no
adjustment options and no instructions. This pane is both: plain-
language instructions for every tab and every door on this
machine, plus the adjustment surface — it runs aicore-adjust
interactively right here in the pane (snapshot-first, ledgered),
so changing this machine's loop/tier sizing never needs a file
hunt. It renders the current loopconfig values from disk at
start, then hands the pane to the adjust menu.

Usage: tab_help.py [--dump]  (default: instructions, then the
interactive aicore-adjust menu on the pane's stdin)
"""
import json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

HELP = """HELP & ADJUST — this machine, in plain language
================================================

WHAT THIS WINDOW IS
  The AI Core window (Herdr): ten tabs over this machine's own
  files and live probes. Nothing here needs the network, and
  nothing here writes except the adjustments you make below.

THE TABS
  Overview       the front page: what the crawl found, whether
                 the seat answers, live status lines.
  Crawl          the survey + census of this machine, and the
                 crawl index (built AFTER model sizing — the
                 crawl order: hardware, then the model search,
                 then the index).
  Agent Work     agent panes/sessions on this machine.
  Pipes & Loops  the registry: every module carded — what it
                 does, how to fix it. Pick a row for its pane.
  Tiers & Seats  the tiers this machine formed and the seat's
                 state; the sizing lives in loopconfig.json.
  Metrics        usage tallies from this machine's collectors.
  Telemetry      service/device state as the collectors see it.
  VMs            this machine's microVM story (Docker Sandboxes
                 setup is your step — the pane explains).
  Deltas         the failure/upgrade stream: every failure lands
                 as a delta; that log is the upgrade backlog.
  Gate           THIS machine's gate state. The Phase 7 gate
                 lives on a reference install — stated, not mirrored.
  Help & Adjust  you are here.

THE DOORS (any terminal)
  aicore-floor status        the script floor — always answers
  aicore-seat "question"     the bundled small model, from weights
  aicore-explain <term>      the explainer (registry + GLOSSARY)
  aicore-adjust              change loop/tier sizing (below)
  aicore-audio-diag          re-run the audio diagnostic
  aicore-microvm-setup       the agent microVM instructions
  The web dashboard (same data, graphical):
      http://127.0.0.1:8099

YOUR STEPS THAT STAY YOURS
  Tailscale:  sudo tailscale up --ssh   (auth is your account
              step; the greeter already installed + enabled the
              service; --ssh also enables Tailscale SSH)
  SSH in:     put your public key in ~/.ssh/authorized_keys
              (the file is staged, waiting) — this machine is
              key-only by design.
  API key:    the dashboard's API tab — paste a frontier
              provider key there and the deep tier uses it;
              the local seat stays the floor.
  MicroVM:    aicore-microvm-setup  (Docker sign-in is yours)
  Install:    the "Install AI Core" icon installs this OS to
              disk from the live session.
  Sudo:       stays your hand. Nothing here publishes or sends.

ADJUSTMENTS
  Loop + tier sizing was set conservatively by the headroom
  grade at first boot. Below, aicore-adjust runs in this pane:
  pick a key, give a value. Every change snapshots the old file
  first and ledgers itself (dashboard -> Changes tab).
"""


def current_values():
    cfg = common.load_json("/var/lib/aicore/loopconfig.json") or {}
    out = ["CURRENT SIZING (/var/lib/aicore/loopconfig.json):"]
    hr = cfg.get("headroom") or {}
    if hr:
        out.append(f"  headroom grade: {hr.get('grade', '?')} "
                   f"({hr.get('effective_threads', '?')} threads, "
                   f"{hr.get('ram_mb', '?')} MB)")
    loops = cfg.get("loops") or {}
    for name, sub in loops.items():
        if isinstance(sub, dict):
            bits = ", ".join(f"{k}={v}" for k, v in sub.items()
                             if k != "adoption")
            out.append(f"  loops.{name}: {bits}")
    tiers = cfg.get("tiers") or {}
    if tiers:
        bits = ", ".join(f"{k}={v}" for k, v in tiers.items()
                         if k != "adoption")
        out.append(f"  tiers: {bits}")
    if not cfg:
        out.append("  (loopconfig not written yet — the greeter "
                   "writes it at first boot)")
    return "\n".join(out)


def render():
    return HELP + "\n" + current_values()


def main():
    if "--dump" in sys.argv:
        print(render())
        return 0
    print(render(), flush=True)
    print("\n--- aicore-adjust (type q to leave the menu; the pane "
          "then idles here) ---\n", flush=True)
    try:
        subprocess.run(["/usr/local/bin/aicore-adjust"])
    except Exception as e:
        print(f"aicore-adjust did not run: {e}", flush=True)
    print("\nAdjust menu closed. Re-run any time: aicore-adjust",
          flush=True)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
