#!/usr/bin/env python3
"""index.py — the crawl index (browsermode4, D13 crawl order).

Zak's correction (2026-12-10, from the browsermode3 metal session):
the crawl FIRST searches model size against hardware and headroom,
THEN indexes. Not the reverse. The greeter therefore runs, in
order: census (hardware) -> headroom + seat sizing (which model
class this machine can carry) -> THIS index -> the rest.

The index is deliberately simple and honest: a keyword-searchable
record set over this machine's own materials — census expectations,
the seat choice, the loopconfig, the setup record, the payload
registry cards, the GLOSSARY terms and the guidance corpus — each
entry carrying its kind + path so the dashboard's search lanes and
the Herdr panes can point at the real file. Written to
/var/lib/aicore/index.json. Stdlib only.
"""
import glob, json, os, time

STATE = "/var/lib/aicore"
OUT = os.path.join(STATE, "index.json")


def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def main():
    entries = []

    def add(kind, title, path, text):
        entries.append({"kind": kind, "title": str(title)[:160],
                        "path": path, "text": str(text)[:1200]})

    census = load_json(os.path.join(STATE, "census",
                                    "expectations.json"), {}) or {}
    if census:
        add("census", "capability census — expectations",
            os.path.join(STATE, "census", "expectations.json"),
            json.dumps(census.get("expectations", census))[:1200])
    seat = load_json(os.path.join(STATE, "seat-choice.json"), {}) or {}
    if seat:
        add("seat-choice",
            "seat sizing — model size searched against hardware "
            "BEFORE this index (crawl order)",
            os.path.join(STATE, "seat-choice.json"),
            json.dumps(seat))
    loopcfg = load_json(os.path.join(STATE, "loopconfig.json"),
                        {}) or {}
    if loopcfg:
        add("loopconfig", "loop + tier sizing (headroom grade)",
            os.path.join(STATE, "loopconfig.json"),
            json.dumps(loopcfg))
    setup = load_json(os.path.join(STATE, "setup-record.json"),
                      {}) or {}
    if setup:
        add("setup-record", "first-boot firing test record",
            os.path.join(STATE, "setup-record.json"),
            json.dumps(setup))
    registry = load_json(
        "/usr/share/aicore/herdr-harness/payload/registry.json",
        {}) or {}
    for c in registry.get("cards", []):
        add("registry", c.get("name", "?"),
            "house PC: " + str(c.get("path", "")),
            (c.get("function", "") + " " + c.get("fix", "")))
    gloss = "/usr/share/aicore/herdr-harness/payload/GLOSSARY.md"
    try:
        term, body = None, []
        for ln in open(gloss).read().splitlines() + ["## END"]:
            if ln.startswith("## "):
                if term:
                    add("glossary", term, gloss, "\n".join(body))
                term, body = ln[3:].strip(), []
            elif term:
                body.append(ln)
    except Exception:
        pass
    for path in sorted(glob.glob(
            "/usr/share/aicore/guidance-corpus/*.md")):
        try:
            txt = open(path).read()
        except Exception:
            continue
        title = next((ln[2:].strip() for ln in txt.splitlines()
                      if ln.startswith("# ")), os.path.basename(path))
        add("guidance", title, path, txt)
    rec = {"built": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "order": "census -> headroom/seat sizing -> index "
                    "(Zak's crawl-order correction, 2026-12-10)",
           "entries": entries}
    os.makedirs(STATE, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(rec, f, indent=1)
    print(f"INDEX_OK entries={len(entries)} -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
