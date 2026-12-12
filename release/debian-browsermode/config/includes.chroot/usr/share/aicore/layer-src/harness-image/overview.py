#!/usr/bin/env python3
"""overview.py — the Overview pane, IN-IMAGE build (browsermode4).

PLAIN: the Herdr window's front page on THIS machine. The greeting
is generated from what the greeter/census actually measured here —
never static claims, never another machine's story. The seat line
is a live probe of this machine's always-seat (127.0.0.1:11435):
when the seat answers, this pane says so and names the door to ask
it through; when it doesn't, this pane says that instead (the owner's
browsermode3 verdict was an Overview that admitted "not available"
while the seat sat unwired — the wiring is this file + the seat
service, and the probe below is the receipt).
"""
import json, os, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

STREAM_EVERY = 20
HEARTBEAT_EVERY = 300
SEAT_HEALTH = "http://127.0.0.1:11435/health"


def webui_status():
    try:
        with urllib.request.urlopen(common.WEBUI_API, timeout=2) as r:
            d = json.load(r)
        return ("up", d)
    except Exception:
        return ("down", None)


def seat_status():
    try:
        with urllib.request.urlopen(SEAT_HEALTH, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def greeting():
    f = common.host_facts()
    exp = common.expectations()
    gr = common.greeter()
    tiers = (exp.get("expectations") or {}).get("tiers", [])
    conv = next((t for t in tiers if t.get("tier") == "conversation"),
                None)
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
    out.append("Here's what the crawl found on this machine: "
               + ", ".join(bits) + ".")
    out.append("")
    out.append("The honest deal on this box:")
    out.append("  - This is a standalone AI Core OS node. The basics —")
    out.append("    the script floor, this window, the explainer, the")
    out.append("    bundled seat — work with no internet at all.")
    if seat_status():
        out.append("  - The always-seat IS answering on this machine")
        out.append("    (probed just now at 127.0.0.1:11435). Ask it:")
        out.append("      aicore-seat \"your question\"   in any terminal,")
        out.append("      or the Ask tab of the web dashboard.")
        out.append("    It is a small model, sized to this hardware at")
        out.append("    install: quick answers in seconds, thoughtful")
        out.append("    ones take longer — that's the patience gradient,")
        out.append("    and it labels itself as the small seat it is.")
    else:
        out.append("  - The always-seat is NOT answering right now")
        out.append("    (probe of 127.0.0.1:11435 failed). Check:")
        out.append("      systemctl status aicore-seat.service")
        out.append("    The floor still answers without it:")
        out.append("      aicore-floor status")
    if conv is not None:
        out.append(f"  - Census conversation tier: {conv.get('status')}.")
    if gr.get("tier_formed"):
        out.append(f"  - Tier formed at the last greeter run: "
                   f"{gr['tier_formed']} ({gr.get('ts', 'time unrecorded')}).")
    out.append("")
    out.append("The doors:")
    out.append("  - This machine's web dashboard:  "
               "http://127.0.0.1:8099  (the real UI — Ask tab included)")
    out.append("  - Ask the floor, in any terminal:  aicore-floor status")
    out.append("  - Explain anything:  aicore-explain <name or question>")
    out.append("  - Change loop/tier sizing:  aicore-adjust   "
               "(also the Help & Adjust tab)")
    out.append("  - New here? The Help & Adjust tab explains every "
               "tab in plain language.")
    out.append("")
    out.append("Held, plainly: sudo stays your hand. The Phase 7 gate "
               "lives on a reference install — the Gate tab shows this "
               "machine's own state and says so.")
    out.append("")
    out.append("- live status -")
    return "\n".join(out)


def status_lines(prev):
    lines, state = [], {}
    w, _ = webui_status()
    state["webui"] = w
    if prev.get("webui") != w:
        lines.append(f"{common.now_str()} - the web dashboard is "
                     f"{'answering' if w == 'up' else 'NOT answering'} "
                     f"at {common.WEBUI}. The floor and this window "
                     f"work either way — they never needed it.")
    s = seat_status()
    state["seat"] = s
    if prev.get("seat") is not None and prev.get("seat") != s:
        lines.append(f"{common.now_str()} - the always-seat is now "
                     f"{'answering' if s else 'NOT answering'} "
                     f"(127.0.0.1:11435).")
    g, stamp = common.gate_state()
    if g and stamp.get("fetched_epoch"):
        age = time.time() - stamp["fetched_epoch"]
        state["gate_age_min"] = int(age // 600)
        if prev.get("gate_age_min") != state["gate_age_min"]:
            lines.append(f"{common.now_str()} - this machine's "
                         f"gate-state.json was last written "
                         f"{stamp.get('fetched_at', '?')} "
                         f"({common.fmt_age(age)}) — see the Gate tab.")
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
                      f"{'up' if w == 'up' else 'down'}; this stream "
                      f"reads files and live probes only.", flush=True)
            time.sleep(STREAM_EVERY)
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    sys.exit(main())
