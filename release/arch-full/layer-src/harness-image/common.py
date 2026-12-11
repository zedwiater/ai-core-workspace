#!/usr/bin/env python3
"""common.py — shared paths + loaders, IN-IMAGE build (browsermode4).

PLAIN: every harness pane reads the same few files — and on THIS
machine they are this machine's own files: the in-image collector's
status/tabs/registry under /var/lib/aicore/dashboard, this machine's
gate-state.json, and the greeter/census state under /var/lib/aicore.
No pane points at another machine's paths: a reference install's files do
not exist here and are never referenced. The payload copies shipped
with the harness are a fallback only, used (and labeled) if a live
file cannot be read. Stdlib only, web-free: panes read files, they
never call the dashboard service (spec S4 web-down rule).
"""
import json, os, time

HOME = os.path.expanduser("~")
HARNESS_HOME = os.environ.get(
    "AICORE_HARNESS_HOME", os.path.join(HOME, "aicore-harness"))
PAYLOAD = os.path.join(HARNESS_HOME, "payload")
DASH = os.environ.get("AICORE_DASHBOARD_DIR",
                      "/var/lib/aicore/dashboard")
REGISTRY_LIVE = os.environ.get(
    "AICORE_REGISTRY_JSON", os.path.join(DASH, "registry.json"))
GATE_LIVE = os.environ.get(
    "AICORE_GATE_JSON", "/var/lib/aicore/gate-state.json")
CLI_PREFIX = os.environ.get("AI_CORE_CLI_PREFIX", "/var/lib/aicore")
CLI_STATE = os.environ.get(
    "AI_CORE_CLI_STATE", os.path.join(CLI_PREFIX, "census"))
WEBUI = "http://127.0.0.1:8099"
WEBUI_API = WEBUI + "/api/state"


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
        stamp = {"source": "/var/lib/aicore/dashboard/registry.json - "
                           "this machine's collector output, read "
                           "directly",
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
    s = {"source": "/var/lib/aicore/gate-state.json - this machine's "
                   "own gate state, read directly",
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
    """This machine's crawl index state (kind + entry count).

    The crawl index lives at /var/lib/aicore/index.json and is built
    AFTER model sizing (the crawl order). Its shape is
    {built, order, entries[]} — reported here as kind + count."""
    d = load_json("/var/lib/aicore/index.json") or {}
    return {"kind": "keyword index over this machine's own records "
                    "(census, seat choice, loopconfig, setup record, "
                    "registry, glossary, guidance corpus)",
            "chunks": len(d.get("entries", []))}


def changes_tail(n=200):
    """Last n lines of the dashboard change ledger, parsed; [] if none.
    The Tiers & Seats tab quotes seat swaps from here (spec S9.2)."""
    path = "/var/lib/aicore/changes.jsonl"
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
