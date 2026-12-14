#!/usr/bin/env python3
"""collect-image.py — the in-image collector (browsermode4).

PLAIN: the real dashboard UI (ported from a reference install's serve.py
shape) reads two files — status.json and tabs.json. On a reference install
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
         "aicore-cpp-seat.service", "aicore-transcribe.service",
         "aicore-live-loops.service", "tailscaled.service",
         "greetd.service"]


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


def probe_json(url, timeout=2):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            status = r.status
            body = r.read().decode("utf-8", "replace")
    except Exception as e:
        # An HTTP error still proves the door answers (e.g. a
        # real Home Assistant returns 401 without a token).
        code = getattr(e, "code", None)
        return code, None
    try:
        return status, json.loads(body)
    except Exception:
        # A 200 with a non-JSON body is still an answer —
        # Frigate's /api/version returns its version as PLAIN
        # TEXT ("0.16.3"); the first version of this probe
        # parsed first and lost the status, reporting a live
        # Frigate as absent (browsermode6 rig finding).
        return status, {"_text": body.strip()[:64]}


def expansion_probes():
    """Frigate / Home Assistant on THIS node first
    (dashboard-expansion spec, 2026-12-10): both ship installed
    and active — the local services are the primary doors
    (Frigate API on 127.0.0.1:5000, HA on 127.0.0.1:8123). An
    owner-configured EXTERNAL instance (expansions.json, from
    the Setup -> Expansion surface) is probed when the local
    service does not answer, and labeled as external."""
    exp = load_json(os.path.join(STATE, "expansions.json"), {}) \
        or {}
    frigate, ha = None, None
    code, ver = probe_json("http://127.0.0.1:5000/api/version")
    if code is not None:
        _, stats = probe_json("http://127.0.0.1:5000/api/stats")
        cam_names = None
        if isinstance(stats, dict) and isinstance(
                stats.get("cameras"), dict):
            cam_names = sorted(stats["cameras"].keys())
        frigate = {"url": "https://127.0.0.1:8971",
                   "api_url": "http://127.0.0.1:5000",
                   "version": ((ver or {}).get("version") or
                               (ver or {}).get("_text"))
                   if isinstance(ver, dict) else None,
                   "cameras": len(cam_names) if cam_names is not
                   None else None,
                   "camera_names": cam_names,
                   "answering": True, "configured": True,
                   "source": "local — this node's own Frigate "
                             "(aicore-frigate.service)"}
    code, _ = probe_json("http://127.0.0.1:8123/api/")
    ha_local = code is not None
    if ha_local:
        ha = {"url": "http://127.0.0.1:8123",
              "answering": True, "configured": True,
              "total": 0,
              "source": "local — this node's own Home "
                        "Assistant (aicore-ha.service)",
              "note": "entity detail needs the owner's HA "
                      "onboarding + token, which are the "
                      "owner's to make in the HA UI"}
    fcfg = exp.get("frigate") or {}
    if frigate is None and fcfg.get("url"):
        base = fcfg["url"].rstrip("/")
        code, ver = probe_json(base + "/api/version")
        _, stats = probe_json(base + "/api/stats")
        cams = None
        if isinstance(stats, dict):
            c = stats.get("cameras")
            if isinstance(c, dict):
                cams = len(c)
            elif isinstance(stats.get("camera_fps"), dict):
                cams = len(stats["camera_fps"])
        frigate = {"url": base,
                   "version": (ver or {}).get("version")
                   if isinstance(ver, dict) else None,
                   "cameras": cams,
                   "answering": code is not None,
                   "configured": True}
    hcfg = exp.get("ha") or {}
    if ha is None and hcfg.get("url"):
        base = hcfg["url"].rstrip("/")
        code, _ = probe_json(base + "/api/")
        ha = {"url": base, "answering": code is not None,
              "configured": True,
              "source": "external — configured by the owner",
              "total": 0 if code is not None else None,
              "note": "configured by the owner (Setup -> "
                      "Expansion); entity detail needs the "
                      "owner's HA token, which is not collected "
                      "here"}
    return frigate, ha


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
    frigate_probe, ha_probe = expansion_probes()
    cpp_up = False
    try:
        with urllib.request.urlopen(
                "http://127.0.0.1:11436/health", timeout=2) as r:
            cpp_up = r.status == 200
    except Exception:
        cpp_up = False
    videos = sorted(glob.glob("/dev/video*"))
    dtotal, dlast = delta_stats()
    services = {u: ("active" if svc_active(u) else "inactive")
                for u in UNITS}
    # SECURITY domain (owner's definition, 2026-12-10): Frigate
    # + Tailscale + key management — the state of those three,
    # read from this machine's own records.
    def _ssh_key_only():
        # Arch form: key-only is set in sshd_config itself by
        # the image customize step (no drop-in on this base).
        for cand in ("/etc/ssh/sshd_config.d/60-aicore.conf",
                     "/etc/ssh/sshd_config"):
            try:
                if "PasswordAuthentication no" in open(cand).read():
                    return True
            except Exception:
                pass
        return False

    def _ssh_keys_present():
        # Direct checks first; home dirs are mode 750, so from
        # the aicore user they can read as absent when a key IS
        # staged (browsermode6 rig finding) — the first-boot
        # battery runs as root and records the door's state;
        # trust its ssh_door verdict as the fallback signal.
        if os.path.exists("/home/diyuser/.ssh/authorized_keys"):
            return True
        if glob.glob("/home/*/.ssh/authorized_keys"):
            return True
        rec = load_json(os.path.join(STATE, "setup-record.json"),
                        {}) or {}
        for c in rec.get("checks", []):
            if c.get("name") == "ssh_door":
                return bool(c.get("pass"))
        return False
    ts_state = "not joined"
    try:
        r = subprocess.run(["tailscale", "status", "--json"],
                           capture_output=True, text=True, timeout=6)
        if r.returncode == 0:
            ts_state = (json.loads(r.stdout).get("BackendState")
                        or "unknown")
    except Exception:
        ts_state = "daemon not answering"
    security = {
        "frigate_answering": bool(frigate_probe and
                                  frigate_probe.get("answering")),
        "frigate_cameras": (frigate_probe or {}).get("cameras"),
        "tailscale_state": ts_state,
        "tailscale_unit": services.get("tailscaled.service"),
        "ssh_key_only": _ssh_key_only(),
        "ssh_authorized_keys": _ssh_keys_present(),
        "api_key_present": bool(
            (load_json(os.path.join(
                STATE, "api-config.json"), {}) or
             {}).get("key"))}
    # MEMORY domain (owner's definition, 2026-12-10): delta
    # growth applied as functional relevance — NOT RAM. The
    # in-image machinery today: the delta stream itself, the
    # transcripts it gains, the change ledger (adjustments),
    # and the .cpp conduit's launch receipts. The relevance
    # fold (matmul classification) runs upstream of the node;
    # the surface shows the growth it feeds on.
    def _count_lines(pat):
        n = 0
        for p in glob.glob(pat):
            try:
                n += sum(1 for ln in open(p) if ln.strip())
            except Exception:
                pass
        return n
    memory_domain = {
        "deltas_total": dtotal,
        "transcripts": _count_lines(os.path.join(
            STATE, "deltas", "transcripts.jsonl")),
        "adjustments_ledgered": _count_lines(os.path.join(
            STATE, "changes.jsonl")),
        "cpp_launch_receipts": _count_lines(os.path.join(
            STATE, "cpp-seats", "seat_receipts.jsonl")),
        "index_entries": index_meta.get("count"),
        "note": "growth = this machine's delta stream, "
                "accumulating across boots on installed "
                "systems; applied as relevance by the routing "
                "and tier adjustments recorded in the change "
                "ledger"}
    exp = census.get("expectations", {}) if isinstance(census, dict) else {}
    budget = exp.get("budget", {}) if isinstance(exp, dict) else {}

    status = {
        "ts": ts, "host": host_block(), "services": services,
        # null, not {}: the dashboard renders a truthy {} as
        # "0 cameras reporting" — a claim this node cannot make.
        # null takes the honest "did not answer" branch. When the
        # owner configures Frigate/HA (Setup -> Expansion), the
        # probe above replaces the null with the live record.
        "frigate": frigate_probe, "go2rtc": None, "ha": ha_probe,
        "security": security, "memory_domain": memory_domain,
        "docker": {},
        "roam": {}, "george": {}, "sampler": {}, "kb_trigger": {},
        "map": {}, "md": {},
        "notes": ["This machine is a standalone AI Core OS node — "
                  "Frigate and Home Assistant ship installed and "
                  "active on it; their sections show this node's "
                  "own services (or say plainly when one is not "
                  "answering)."],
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
    }, {
        "idx": 1, "name": "aicore-seat-cpp (.cpp seat, via the "
                          "conduit)", "port": 11436,
        "role": "The same bundled model, launched THROUGH the "
                ".cpp conduit (conduit_control): the conduit "
                "composes the seat's launch packet + the GLOSSARY, "
                "fit-checks the machine, records a launch receipt "
                "(packet + glossary SHA-256), then execs "
                "llama-server. This is the custom-seats path "
                "running in-image (browsermode6, D4) — add seats "
                "by editing /var/lib/aicore/cpp-seats/seats.json.",
        "model": "model.gguf under /usr/share/aicore/seat, driven "
                 "by /usr/share/aicore/cpp-seats/conduit_control",
        "live": cpp_up, "pinned": False,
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
    # with reference-install paths labeled as reference-install paths — they describe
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
    # The payload registry is scrubbed at build staging
    # (browsermode6 profile scrub): cards describing another
    # install's private paths never ship. What arrives here is
    # stack-generic and is carried as-is.
    for c in raw_cards:
        cards.append(dict(c))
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
