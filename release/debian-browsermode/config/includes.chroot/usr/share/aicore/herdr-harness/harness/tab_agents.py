#!/usr/bin/env python3
"""tab_agents.py — the Agent Work tab, PC view (spec S9.2).

PLAIN: the herd — the pane agents Herdr's own socket knows about in
this session, blocked first and loudest, then the pane inventory from
the session snapshot. Herdr's socket is the one source the web-down
rule cannot cover (agents ARE Herdr state), so this tab asks the
herdr binary directly; if it cannot answer, the tab says so. If no
agent is reporting, the tab says that too — an empty herd, stated,
is the truth this tab exists to show.

Usage: tab_agents.py [--dump]   (default: redraw every 30 s)
"""
import json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 30
STATE_ORDER = {"blocked": 0, "working": 1, "idle": 2, "done": 3,
               "unknown": 4}


def herdr(*args, timeout=10):
    binary = os.environ.get("HERDR_BIN", "herdr")
    session = os.environ.get("AICORE_HERDR_SESSION", "aicore")
    try:
        r = subprocess.run([binary, "--session", session, *args],
                           capture_output=True, text=True, timeout=timeout)
        return json.loads(r.stdout).get("result", {})
    except Exception:
        return None


def render():
    f = common.host_facts()
    session = os.environ.get("AICORE_HERDR_SESSION", "aicore")
    out = [f"AGENT WORK - the herd in Herdr session '{session}' "
           f"on {f['host']}", ""]
    res = herdr("agent", "list")
    if res is None:
        out.append("Herdr's socket did not answer just now - this tab "
                   "cannot see the herd and will not invent one.")
        return "\n".join(out)
    agents = res.get("agents", [])
    if agents:
        def key(a):
            return STATE_ORDER.get(str(a.get("state", "unknown")).lower(), 4)
        for a in sorted(agents, key=key):
            out.append(f"[{a.get('state', '?')}] {a.get('name', '?')} "
                       f"- pane {a.get('pane_id', '?')}")
            detail = (a.get("detail") or a.get("task") or "").strip()
            if detail:
                out.append(f"      {detail[:160]}")
        out.append("")
    snap = herdr("api", "snapshot")
    panes = []
    if snap:
        snap = snap.get("snapshot", snap)
        ws_labels = {w.get("workspace_id"): w.get("label", "?")
                     for w in snap.get("workspaces", [])}
        tab_labels = {t.get("tab_id"): t.get("label", "?")
                      for t in snap.get("tabs", [])}
        for p in snap.get("panes", []):
            panes.append((ws_labels.get(p.get("workspace_id"), "?"),
                          tab_labels.get(p.get("tab_id"), "?"),
                          p.get("pane_id", "?"),
                          p.get("agent_status", "unknown"),
                          p.get("terminal_title_stripped", "")))
    out.append(f"Pane agents reporting: {len(agents)} - panes in this "
               f"session: {len(panes)}")
    if not agents:
        out.append("No pane agent is reporting a state right now - the "
                   "herd is quiet, not hidden. The panes below are this "
                   "window's own; their agent status is Herdr's word.")
    if panes:
        out.append("")
        out.append("Panes (blocked first):")
        def pkey(row):
            return STATE_ORDER.get(str(row[3]).lower(), 4)
        for ws_label, tab_label, pid, st, title in sorted(panes, key=pkey):
            line = f"  [{st}] {pid} - {ws_label} / {tab_label}"
            if title:
                line += f" - {title[:60]}"
            out.append(line)
    out.append("")
    out.append("Seats and services are not Herdr state and never appear "
               "here as agents - see Tiers & Seats and Telemetry.")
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
