#!/usr/bin/env python3
"""tab_crawl.py — the Crawl tab, in-image view (spec S9.2).

PLAIN: what the crawl found on this machine — the strange-system
survey the CLI segment ran here, the census classes this box holds,
what pipes/paths the survey suggested, and how much of the house the
semantic index covers. Sources: the CLI segment's own state files
(survey.json, index.json) and the dashboard's census.json, all read
directly from disk on this machine at render time.

Usage: tab_crawl.py [--dump]   (default: redraw every 30 s)
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 30


def render():
    f = common.host_facts()
    sv = common.survey()
    cen = common.dash_census()
    idx = common.cli_index()
    out = [f"CRAWL - what the survey found on this machine ({f['host']})", ""]
    find = sv.get("findings") or {}
    if find:
        out.append(f"Survey: {sv.get('generated', 'survey.py')} at "
                   f"{sv.get('ts', '?')} on {find.get('host', '?')}")
        out.append(f"  OS: {find.get('os', '?')}")
        cpu = find.get("cpu") or {}
        if cpu:
            out.append(f"  CPU: {cpu.get('model', '?')} "
                       f"({cpu.get('logical_threads', '?')} threads)")
        ram = find.get("ram") or {}
        if ram:
            out.append(f"  RAM: {ram.get('total_mb', '?')} MB total, "
                       f"{ram.get('available_mb', '?')} MB available")
        gpus = find.get("gpus") or []
        if gpus:
            gs = ", ".join(f"{g.get('vendor', '?')} {g.get('vram_gb', '?')} GB"
                           for g in gpus)
            out.append(f"  Graphics: {gs}")
        if find.get("disk_free_gb") is not None:
            out.append(f"  Disk free: {find['disk_free_gb']} GB")
        bins = find.get("binaries") or {}
        if bins:
            found = [k for k, v in bins.items() if v]
            missing = [k for k, v in bins.items() if not v]
            out.append(f"  Tools found: {', '.join(found) or 'none'}")
            if missing:
                out.append(f"  Tools absent: {', '.join(missing)}")
        ports = find.get("listening_ports") or []
        if ports:
            out.append(f"  Listening ports seen: {len(ports)} "
                       f"({', '.join(str(p) for p in ports[:18])}"
                       f"{'...' if len(ports) > 18 else ''})")
    else:
        out.append("No survey state on this machine yet - the "
                   "greeter writes it at first boot:")
        out.append("  systemctl status aicore-greeter.service")
    out.append("")
    tm = cen.get("this_machine") or {}
    if tm:
        out.append("Census - this machine's classes:")
        out.append(f"  Classes present: "
                   f"{', '.join(tm.get('classes_present', [])) or '?'}")
        note = (tm.get("class_note") or "").strip()
        if note:
            out.append(f"  {note[:300]}")
        out.append(f"  (census generated {cen.get('generated', '?')}, "
                   f"source: {cen.get('source', '?')})")
    out.append("")
    cards = sv.get("cards") or []
    sugg = sv.get("suggestions") or []
    out.append(f"Survey cards: {len(cards)} - suggested pipes/paths: "
               f"{len(sugg)}")
    for s in sugg[:12]:
        if isinstance(s, dict):
            out.append(f"  - {s.get('title') or s.get('name') or s}")
            why = (s.get("why") or s.get("reason") or "").strip()
            if why:
                out.append(f"      {why[:160]}")
        else:
            out.append(f"  - {s}")
    out.append("")
    out.append(f"Semantic index on this PC: kind {idx.get('kind', '?')}, "
               f"{idx.get('chunks', '?')} chunks (CLI segment state).")
    out.append("This tab is a window on the crawl's own records - it "
               "suggests nothing itself and changes nothing.")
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
