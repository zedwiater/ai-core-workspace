#!/usr/bin/env python3
"""collect-image.py — the in-image collector (browsermode4).

PLAIN: the real dashboard UI (ported from the house PC's serve.py
shape) reads two files — status.json and tabs.json. On the house PC
those come from the house collectors over house sources. THIS
collector produces the same shapes from THIS machine's own sources:
the census, the loopconfig, the setup record, the seat service, the
audio state file, the deltas directory, the payload registry and the
GLOSSARY. House-only sections (Frigate, Home Assistant, the house
router) are present with honest empty shapes and a note — never
fabricated data, never a missing key for the UI to trip on.

Used by: the greeter (first copy), the dashboard service (refresh),
and written to /var/lib/aicore/dashboard/ where the Herdr harness
panes read the same files (web-down rule: panes read files, never
the service). Stdlib only.
"""
import glob, json, os, subprocess, time
import urllib.request

STATE = "/var/lib/aicore"
OUTDIR = os.path.join(STATE, "dashboard")
SEAT_HEALTH = "http://127.0.0.1:11435/health"
UNITS = ["aicore-census.service", "aicore-greeter.service",
         "aicore-floor.service", "aicore-dashboard.service",
         "aicore-firstboot.service", "aicore-seat.service",
         "aicore-live-loops.service", "tailscaled.service",
         "lightdm.service"]


def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def svc_active(unit):
    try:
        r = subprocess.run(["systemctl", "is-active", unit],
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip() == "active"
    except Exception:
        return False


def seat_probe():
    try:
        with urllib.request.urlopen(SEAT_HEALTH, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def host_block():
    load = os.getloadavg()
    mem = {}
    try:
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            mem[k.strip()] = int(v.split()[0])
    except Exception:
        pass
    total = mem.get("MemTotal", 0) or 1
    used_pct = round(100.0 * (total - mem.get("MemAvailable", 0)) / total, 1)
    try:
        up = float(open("/proc/uptime").read().split()[0])
    except Exception:
        up = 0
    return {"loadavg": [round(x, 2) for x in load],
            "mem_used_pct": used_pct, "uptime_s": int(up)}


def delta_stats():
    total, last = 0, []
    for path in sorted(glob.glob(os.path.join(STATE, "deltas", "*.jsonl"))):
        try:
            lines = open(path).read().strip().splitlines()
        except Exception:
            continue
        for ln in lines:
            if not ln.strip():
                continue
            # Asks ride the delta stream (browsermode5) but they
            # are conversations, not failures — the failure
            # total must not count them.
            try:
                if json.loads(ln).get("kind") == "ask":
                    continue
            except Exception:
                pass
            total += 1
        for ln in lines[-3:]:
            try:
                last.append(json.loads(ln))
            except Exception:
                pass
    return total, last[-8:]


def glossary_terms():
    path = "/usr/share/aicore/herdr-harness/payload/GLOSSARY.md"
    terms, term, body = [], None, []
    try:
        lines = open(path).read().splitlines()
    except Exception:
        return terms
    for ln in lines:
        if ln.startswith("## "):
            if term:
                terms.append({"term": term, "body": "\n".join(body).strip()})
            term, body = ln[3:].strip(), []
        elif term:
            body.append(ln)
    if term:
        terms.append({"term": term, "body": "\n".join(body).strip()})
    return terms


def collect():
    ts = now()
    census = load_json(os.path.join(STATE, "census", "expectations.json"), {}) or {}
    loopcfg = load_json(os.path.join(STATE, "loopconfig.json"), {}) or {}
    setup = load_json(os.path.join(STATE, "setup-record.json"), {}) or {}
    audio = load_json(os.path.join(STATE, "audio-state.json"), {}) or {}
    gate = load_json(os.path.join(STATE, "gate-state.json"), {}) or {}
    seat_choice = load_json(os.path.join(STATE, "seat-choice.json"),
                            {}) or {}
    _idx = load_json(os.path.join(STATE, "index.json"), {}) or {}
    index_meta = {"built": _idx.get("built"),
                  "count": len(_idx.get("entries", []))}
    seat_up = seat_probe()
    videos = sorted(glob.glob("/dev/video*"))
    dtotal, dlast = delta_stats()
    exp = census.get("expectations", {}) if isinstance(census, dict) else {}
    budget = exp.get("budget", {}) if isinstance(exp, dict) else {}

    services = {u: ("active" if svc_active(u) else "inactive")
                for u in UNITS}
    status = {
        "ts": ts, "host": host_block(), "services": services,
        # null, not {}: the dashboard renders a truthy {} as
        # "0 cameras reporting" — a claim this node cannot make.
        # null takes the honest "did not answer" branch.
        "frigate": None, "go2rtc": None, "ha": None, "docker": {},
        "roam": {}, "george": {}, "sampler": {}, "kb_trigger": {},
        "map": {}, "md": {},
        "notes": ["This machine is a standalone AI Core OS node — no "
                  "house Frigate / Home Assistant / router on this "
                  "box, so those sections are honestly empty here."],
    }

    seats = [{
        "idx": 0, "name": "aicore-seat (always-seat)", "port": 11435,
        "role": "The bundled small model, seated at install and sized "
                "to this machine's headroom (crawl order: model sizing "
                "before indexing). Answers simple questions from "
                "weights; quick asks land in seconds, thoughtful ones "
                "take longer — the patience gradient.",
        "model": "model.gguf under /usr/share/aicore/seat (see "
                 "PAYLOAD.md for the pinned hash)",
        "live": seat_up, "pinned": False,
    }]
    tiers = []
    for name, tmo in (("Quick (floor + scripts)", "tiers.quick_timeout_s"),
                      ("Balanced (seat)", "tiers.balanced_timeout_s"),
                      ("Deep (seat, patient)", "tiers.deep_timeout_s")):
        tiers.append({"name": name, "port": 11435,
                      "purpose": f"timeout budget key {tmo} in "
                                 f"loopconfig.json — adjustable with "
                                 f"aicore-adjust"})
    if isinstance(loopcfg.get("tiers"), dict):
        tiers.append({"name": "Loop tiers (loopconfig)",
                      "port": 0,
                      "purpose": json.dumps(loopcfg["tiers"])[:400]})

    registry = load_json(
        "/usr/share/aicore/herdr-harness/payload/registry.json", {}) or {}
    raw_cards = registry.get("cards", []) if isinstance(registry, dict) else []
    # This machine's OWN modules first (real paths, in-image), each
    # carded from its own docstring; then the stack registry cards,
    # with house-PC paths labeled as house-PC paths — they describe
    # the house stack's modules and do not pretend to live here.
    cards = []
    for path in sorted(glob.glob("/usr/libexec/aicore/*.py")) + \
            sorted(glob.glob("/usr/libexec/aicore/*.sh")):
        name = os.path.basename(path)
        doc = ""
        try:
            for ln in open(path).read().splitlines()[1:40]:
                t = ln.strip().strip('"').strip("#").strip()
                if t and not t.startswith(("import ", "from ", "set -",
                                           "#!/")):
                    doc = t
                    break
        except Exception:
            pass
        try:
            size = os.path.getsize(path)
        except Exception:
            size = 0
        cards.append({
            "name": name, "path": path,
            "group": "Pipes & Loops — loops/ (this machine)",
            "kind": "code",
            "function": f"{name} — {doc}" if doc else name,
            "door": "this machine (baked-in layer)",
            "fix": f"Edit {path} (it is installed from the layer "
                   f"source /usr/share/aicore/layer-src at image "
                   f"build); restart the matching aicore-* unit.",
            "bytes": size, "explainer": doc, "sop": None})
    for c in raw_cards:
        c = dict(c)
        for k in ("path", "fix"):
            if isinstance(c.get(k), str):
                c[k] = c[k].replace("~/george-lab/",
                                    "house PC: ~/george-lab/")
        if isinstance(c.get("sop"), dict):
            sop = dict(c["sop"])
            if isinstance(sop.get("path"), str):
                sop["path"] = sop["path"].replace(
                    "~/george-lab/", "house PC: ~/george-lab/")
            c["sop"] = sop
        cards.append(c)
    sops = []
    for path in sorted(glob.glob("/usr/share/aicore/guidance-corpus/*.md")):
        try:
            txt = open(path).read()
        except Exception:
            continue
        title = next((ln[2:].strip() for ln in txt.splitlines()
                      if ln.startswith("# ")), os.path.basename(path))
        sops.append({"path": path, "nest": "Guidance corpus",
                     "title": title, "body": txt[:6000]})

    tabs = {
        "ts": ts, "seats": seats, "tiers": tiers,
        "held": {"age_s": None, "sections": {}, "kitchen_gate": None,
                 "soul_chars": None, "soul_limit": None,
                 "hermes_db_mb": None},
        # The reality block MUST keep the house dashboard's field
        # shapes (the ported app.js renders it unmodified): caps is
        # a LIST of {file, chars, cap, headroom}, cams an object
        # {as_of, lines}, the seats objects {name, model_file,
        # answering, as_of}. Build A's collector emitted a dict
        # for caps and the Overview threw on .map — the page sat
        # on its loading placeholder (rig-caught, build C fix).
        "reality": {"compiled_at": ts, "age_s": 0,
                    "deep_seat": {
                        "name": "aicore-seat (deep budget)",
                        "model_file": "/usr/share/aicore/seat/"
                                      "model.gguf",
                        "answering": bool(seat_up), "as_of": ts},
                    "quick_seat": {
                        "name": "aicore-seat (quick budget)",
                        "model_file": "/usr/share/aicore/seat/"
                                      "model.gguf",
                        "answering": bool(seat_up), "as_of": ts},
                    "gateway": {"active": "n/a — standalone node",
                                "main_pid": None, "as_of": ts},
                    "caps": [
                        {"file": "seat sizing (seat-choice.json)",
                         "chars": seat_choice.get("bundled"),
                         "cap": seat_choice.get(
                             "largest_viable_class"),
                         "headroom": seat_choice.get("usable_mb")},
                        {"file": "camera loop (loopconfig)",
                         "chars": (loopcfg.get("camera") or {}).get(
                             "mode"),
                         "cap": "headroom-graded",
                         "headroom": loopcfg.get("group")}],
                    "cams": {"as_of": ts,
                             "lines": [f"{v} — present (census)"
                                       for v in videos] or
                                      ["no /dev/video* on this "
                                       "machine at collect time"]},
                    "mirrors": {},
                    "semindex": {"updated_at": index_meta.get("built"),
                                 "records_total": index_meta.get(
                                     "count")},
                    "lifeos": {"last_export":
                               "n/a — standalone node"},
                    "drift": []},
        "deltas": {"failures_total": dtotal, "by_where": {},
                   "by_class_recent": {}, "last": dlast,
                   "uncovered_total": 0, "uncovered_last": []},
        "router": {"total": 0, "by_class": {}, "by_route": {},
                   "miss_table": [], "coverage": None},
        "frigate_db": {}, "ha_extra": {},
        "usage": {"router_use": 0, "quick_actions": 0,
                  "quick_queries_total": 0, "dwell_total": 0,
                  "training_queue_lines": 0,
                  "basis_deltas": dtotal, "reminders_lines": 0},
        "sops": sops,
        "rules": {"phrases": [], "agents": None, "engram": None},
        "gates": gate.get("conditions", []),
        "explainer": glossary_terms(),
        "files": {"cards": cards},
        "dataops": {}, "routes": {},
        "census": census,
        "mirror": {},
        "gate": gate,
        "setup_record": setup,
        "loopconfig": loopcfg,
        "audio": audio,
    }
    # Side files for the Herdr panes (they read the same dir):
    # registry.json (the payload registry, as shipped) and
    # census.json (this machine's census expectations).
    try:
        os.makedirs(OUTDIR, exist_ok=True)
        with open(os.path.join(OUTDIR, "registry.json"), "w") as f:
            json.dump(registry, f, indent=1)
        with open(os.path.join(OUTDIR, "census.json"), "w") as f:
            json.dump(census, f, indent=1)
    except Exception:
        pass
    return status, tabs


def main():
    status, tabs = collect()
    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, "status.json"), "w") as f:
        json.dump(status, f, indent=1)
    with open(os.path.join(OUTDIR, "tabs.json"), "w") as f:
        json.dump(tabs, f, indent=1)
    print(f"COLLECT_OK -> {OUTDIR} seat_live="
          f"{tabs['seats'][0]['live']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
