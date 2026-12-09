#!/usr/bin/env python3
"""common.py — shared paths + loaders for the AI Core harness, PC build.

PLAIN: every harness pane reads the same few files — and on this PC
they are this machine's own live files, because this is the canonical
box: the dashboard's registry.json and gate.json under ~/george-lab,
read directly at render time, and the CLI segment's own state
(greeter/census) measured on this PC. The payload copies shipped with
the harness are a fallback only, used (and labeled) if a live file
cannot be read. The GLOSSARY ships in the payload. Stdlib only,
web-free: nothing here ever calls the dashboard service (spec S4
web-down rule).
"""
import json, os, time

HOME = os.path.expanduser("~")
HARNESS_HOME = os.environ.get(
    "AICORE_HARNESS_HOME", os.path.join(HOME, "aicore-harness"))
PAYLOAD = os.path.join(HARNESS_HOME, "payload")
DASH = os.path.join(HOME, "george-lab", "dashboard")
REGISTRY_LIVE = os.environ.get(
    "AICORE_REGISTRY_JSON", os.path.join(DASH, "registry.json"))
GATE_LIVE = os.environ.get(
    "AICORE_GATE_JSON", os.path.join(DASH, "gate.json"))
CLI_PREFIX = os.environ.get(
    "AI_CORE_CLI_PREFIX", os.path.join(HOME, "aicore-cli"))
CLI_STATE = os.environ.get(
    "AI_CORE_CLI_STATE", os.path.join(CLI_PREFIX, "state"))
WEBUI = "http://127.0.0.1:8100"
WEBUI_API = WEBUI + "/api/status"


def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def registry():
    """(cards, stamp) — this PC's registry, read live; payload fallback.

    The live source is the dashboard's own registry.json on this
    machine. The stamp is synthesized from the file itself (its mtime
    and its own "generated" field) and carries live=True so renderers
    label the source honestly. Only if the live file cannot be read
    does the shipped payload copy answer, labeled live=False.
    """
    d = load_json(REGISTRY_LIVE)
    if isinstance(d, dict) and d.get("cards"):
        cards = d["cards"]
        try:
            mt = os.path.getmtime(REGISTRY_LIVE)
        except Exception:
            mt = None
        stamp = {"source": "PC ~/george-lab/dashboard/registry.json - "
                           "read directly on this machine",
                 "fetched_at": ts_str(mt) if mt else "?",
                 "fetched_epoch": mt,
                 "cards": len(cards),
                 "generated": d.get("generated"),
                 "live": True}
        return cards, stamp
    d = load_json(os.path.join(PAYLOAD, "registry.json"), {}) or {}
    stamp = load_json(os.path.join(PAYLOAD, "STAMP.json"), {}) or {}
    stamp = dict(stamp, live=False)
    return d.get("cards", []), stamp


def payload_stamp():
    return load_json(os.path.join(PAYLOAD, "STAMP.json"), {}) or {}


def gate_state():
    """(gate_dict, stamp_dict) — the gate, read from its own home.

    gate.json on THIS PC is the Phase 7 gate's single source of truth;
    there is no mirror here because there is nothing to mirror from.
    The stamp is the file's own mtime, so renderers can state the
    file's age truthfully.
    """
    g = load_json(GATE_LIVE)
    if not g:
        return None, {}
    try:
        mt = os.path.getmtime(GATE_LIVE)
    except Exception:
        mt = None
    s = {"source": "PC ~/george-lab/dashboard/gate.json - the gate's "
                   "own file, read directly on this machine",
         "fetched_at": ts_str(mt) if mt else "?",
         "fetched_epoch": mt}
    return g, s


def dash_file(name):
    """A file from this PC's dashboard directory, read directly."""
    return load_json(os.path.join(DASH, name))


def tabs():
    """The dashboard collectors' tabs.json — the §9.2 source for the
    Crawl / Tiers & Seats (collectors part) / Metrics / Telemetry /
    Deltas tabs. Read from disk at render time (web-down rule)."""
    return dash_file("tabs.json") or {}


def dash_status():
    """The dashboard collectors' status.json (services / Frigate / HA)."""
    return dash_file("status.json") or {}


def dash_census():
    """The dashboard's census.json (machine classes + this machine)."""
    return dash_file("census.json") or {}


def survey():
    """The CLI segment's survey of this machine (Crawl tab source)."""
    return cli_state("survey.json") or {}


def cli_index():
    """The CLI segment's semantic index state (kind + chunk count)."""
    d = cli_state("index.json") or {}
    return {"kind": d.get("kind"), "chunks": d.get("chunks")}


def changes_tail(n=200):
    """Last n lines of the dashboard change ledger, parsed; [] if none.
    The Tiers & Seats tab quotes seat swaps from here (spec S9.2)."""
    path = os.path.join(DASH, "changes.jsonl")
    rows = []
    try:
        with open(path) as f:
            lines = f.readlines()[-n:]
    except Exception:
        return rows
    for ln in lines:
        try:
            rows.append(json.loads(ln))
        except Exception:
            pass
    return rows


def cli_state(name):
    return load_json(os.path.join(CLI_STATE, name))


def expectations():
    return cli_state("expectations.json") or {}


def greeter():
    return cli_state("greeter.json") or {}


def glossary_terms():
    """Parse GLOSSARY.md -> [(term, plain, precise)] in file order."""
    path = os.path.join(PAYLOAD, "GLOSSARY.md")
    terms, cur = [], None
    try:
        lines = open(path).read().splitlines()
    except Exception:
        return terms
    for ln in lines:
        if ln.startswith("**") and ln.endswith("**") and len(ln) > 4:
            cur = {"term": ln[2:-2].strip(), "plain": "", "precise": ""}
            terms.append(cur)
        elif cur is not None and ln.startswith("- PLAIN:"):
            cur["plain"] = ln.split(":", 1)[1].strip()
        elif cur is not None and ln.startswith("- PRECISE:"):
            cur["precise"] = ln.split(":", 1)[1].strip()
    return [(t["term"], t["plain"], t["precise"]) for t in terms]


def host_facts():
    """Live-measured facts about this machine (never static strings)."""
    facts = {"host": os.uname().nodename, "threads": os.cpu_count() or 0}
    try:
        mem = {}
        for ln in open("/proc/meminfo"):
            k, _, v = ln.partition(":")
            if k in ("MemTotal", "MemAvailable"):
                mem[k] = int(v.split()[0]) // 1024  # MiB
        facts["ram_total_mib"] = mem.get("MemTotal")
        facts["ram_avail_mib"] = mem.get("MemAvailable")
    except Exception:
        pass
    try:
        st = os.statvfs("/")
        facts["disk_free_gb"] = round(st.f_bavail * st.f_frsize / 1e9, 1)
    except Exception:
        pass
    try:
        facts["load1"] = round(os.getloadavg()[0], 2)
    except Exception:
        pass
    return facts


def fmt_age(seconds):
    if seconds is None:
        return "unknown age"
    seconds = int(seconds)
    if seconds < 90:
        return f"{seconds}s old"
    if seconds < 5400:
        return f"{seconds // 60}m old"
    if seconds < 172800:
        return f"{seconds // 3600}h old"
    return f"{seconds // 86400}d old"


def now_str():
    return time.strftime("%H:%M:%S")


def ts_str(ts):
    try:
        return time.strftime("%Y-%m-%d %H:%M %Z", time.localtime(ts))
    except Exception:
        return str(ts)
