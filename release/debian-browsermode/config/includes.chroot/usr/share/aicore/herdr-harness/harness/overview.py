#!/usr/bin/env python3
"""overview.py — the persistent overview pane (spec S9.1).

PLAIN: this is the Herdr window's living front page. On start it prints
the greeting — plain sentences generated from what the greeter/census
actually measured on THIS PC, never static claims — then it streams
timestamped status sentences as things change. It is a renderer over
files and live probes, not a data store: kill it and its replacement
replays from the same sources, losing scrollback, never truth.
"""
import json, os, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

STREAM_EVERY = 20          # seconds between probe cycles
HEARTBEAT_EVERY = 300      # seconds between "still here" lines


def webui_status():
    try:
        with urllib.request.urlopen(common.WEBUI_API, timeout=2) as r:
            d = json.load(r)
        return ("up", d)
    except Exception:
        return ("down", None)


def greeting():
    f = common.host_facts()
    exp = common.expectations()
    gr = common.greeter()
    tiers = (exp.get("expectations") or {}).get("tiers", [])
    conv = next((t for t in tiers if t.get("tier") == "conversation"), None)
    out = []
    out.append(f"AI Core is up on this machine ({f['host']}).")
    out.append("")
    bits = [f"{f['threads']} threads"]
    if f.get("ram_total_mib"):
        bits.append(f"{round(f['ram_total_mib'] / 1024, 1)} GB of memory")
    gpus = exp.get("gpus")
    if isinstance(gpus, list):
        def gpu_name(g):
            return g.get("name", str(g)) if isinstance(g, dict) else str(g)
        bits.append("no graphics card found" if not gpus
                    else f"graphics: {', '.join(gpu_name(g) for g in gpus)[:60]}")
    out.append("Here's what I found on this machine: " + ", ".join(bits) + ".")
    out.append("")
    out.append("So here's the honest deal on this box:")
    out.append("  - This PC is the CANONICAL machine - the house brain. The")
    out.append("    seats, the Phase 7 gate, the registry and the full")
    out.append("    dashboard live here. The basics on this box - the script")
    out.append("    floor, this window, the explainer - work with no internet")
    out.append("    at all.")
    if conv is not None:
        if str(conv.get("status", "")).startswith("unavailable"):
            out.append("  - A conversation seat at the floor tier: not")
            out.append("    available - the CLI census carries none. The seats")
            out.append("    this house runs live on this same machine, behind")
            out.append("    the full dashboard. Nothing here will pretend")
            out.append("    otherwise.")
        else:
            out.append(f"  - Conversation seat here: {conv.get('status')}.")
    if gr.get("tier_formed"):
        out.append(f"  - Tier formed at the last greeter run: {gr['tier_formed']}"
                   f" ({gr.get('ts', 'time unrecorded')}).")
    out.append("")
    out.append("The doors:")
    out.append("  - Ask the floor, in any terminal:  aicore-floor status")
    out.append("  - Explain anything:  aicore-explain <name or question> - or pick a")
    out.append("    row in the Pipes & Loops tab and its pane opens beside it.")
    out.append("  - This machine's full web dashboard:  "
               "http://127.0.0.1:8099")
    out.append(f"  - The CLI segment's own small web page:  {common.WEBUI}")
    out.append("")
    out.append("Held, plainly: sudo stays your hand. Nothing here publishes or")
    out.append("sends anything on its own.")
    out.append("")
    out.append("- live status -")
    return "\n".join(out)


def status_lines(prev):
    """Probe this PC; return (lines_to_print, new_state)."""
    lines, state = [], {}
    w, d = webui_status()
    state["webui"] = w
    if prev.get("webui") != w:
        if w == "up":
            lines.append(f"{common.now_str()} - the CLI web dashboard is "
                         f"answering at {common.WEBUI} (tier formed: "
                         f"{d.get('tier_formed', '?')}).")
        else:
            lines.append(f"{common.now_str()} - the CLI web dashboard is NOT "
                         f"answering at {common.WEBUI}. The floor and this "
                         f"window still work - they never needed it.")
    g, stamp = common.gate_state()
    if g and stamp.get("fetched_epoch"):
        age = time.time() - stamp["fetched_epoch"]
        state["gate_age_min"] = int(age // 600)
        if prev.get("gate_age_min") != state["gate_age_min"]:
            lines.append(f"{common.now_str()} - the Phase 7 gate file on "
                         f"this PC (/var/lib/aicore/dashboard/gate.json) was "
                         f"last written {stamp.get('fetched_at', '?')} "
                         f"({common.fmt_age(age)}) - see the Gate tab.")
    elif prev.get("gate_age_min") != -1:
        state["gate_age_min"] = -1
        lines.append(f"{common.now_str()} - no gate.json readable at "
                     f"/var/lib/aicore/dashboard/gate.json on this PC (the "
                     f"Gate tab says so too, honestly).")
    f = common.host_facts()
    state["disk"] = f.get("disk_free_gb")
    if prev.get("disk") is not None and state["disk"] is not None \
            and abs(prev["disk"] - state["disk"]) >= 1.0:
        lines.append(f"{common.now_str()} - disk free on / is now "
                     f"{state['disk']} GB.")
    return lines, state


def main():
    print(greeting(), flush=True)
    prev, last_beat = {}, time.time()
    while True:
        try:
            lines, prev = status_lines(prev)
            for ln in lines:
                print(ln, flush=True)
            if time.time() - last_beat >= HEARTBEAT_EVERY:
                last_beat = time.time()
                w, _ = webui_status()
                print(f"{common.now_str()} - still here. Web dashboard "
                      f"{'up' if w == 'up' else 'down'}; this stream reads "
                      f"files and live probes only.", flush=True)
            time.sleep(STREAM_EVERY)
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    sys.exit(main())
