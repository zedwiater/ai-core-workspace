#!/usr/bin/env python3
"""aicore dashboard — the REAL dashboard UI, base-agnostic.

Arch-track port (2026-12-10 rev2): this server and its UI are the
shared layer's dashboard, ported from the Debian track where the
real 20+-tab UI first landed in-image (browsermode4) and grew its
browsermode5 surfaces. Before this port the Arch layer served only
a 77-line expectation-table page at :8099 — Zak's verdict on that
class of page: not the real UI. This server serves the actual AI
Core dashboard — the same index.html + app.js the house PC runs
(house-specific source labels adapted) — backed by THIS machine's
own data: status.json / tabs.json come from the in-image collector
(collect-image.py) over this machine's census, loopconfig, setup
record, seat, audio state and deltas.

Backend honesty, per endpoint:
  REAL here: /api/state, /api/tiers, /api/ask (the always-seat on
  127.0.0.1:11435, with the aicore-seat CLI as fallback),
  /api/gate (this machine's own gate-state.json), /api/search +
  /api/semantic + /api/onesearch (this machine's crawl index,
  index.json), /api/control (this machine's own units),
  /api/changes (this machine's delta/change records),
  /api/actions (this machine's own action list).
  HONEST STUB: the change desk (/api/change/*) and house control
  (/api/control/run for house devices, /api/action/run for house
  pipes) — that machinery lives on the house PC; the endpoints
  answer with the reason on their face instead of pretending.

Shared-layer additions (browsermode5 on the Debian track,
ported with the server):
  /api/apiconfig — the API tab's backend: the owner picks a
  frontier provider and pastes THEIR key; it is stored on this
  machine only (/var/lib/aicore/api-config.json, mode 0600) and
  read back only as provider + key_present (the key itself is
  never served). When a key exists, the deep tier of /api/ask
  escalates to that provider; the local seat stays the floor.
  /api/ask — a seat REFUSAL is never shipped as an ok answer:
  refusal (or seat-down) escalates frontier (if keyed) -> the
  DuckDuckGo web fallback (Dec-5 ruling) -> an honest soft-fail.
  Every ask lands in the delta stream (deltas/asks.jsonl).
  /api/local/state + /api/local/control — this machine's own
  device controls (speakers/mic/camera/units) via the root
  helper on /run/aicore/control.sock (local-control.py).
  /api/setup — the Setup surface: paths, the setup record, the
  audio verdict in plain language (M11).
  /api/planner — local calendar + reminders (planner.json).
  /api/dictate — speech-to-text through the owner's OpenAI key
  when one is configured; otherwise the named gap (no offline
  speech-to-text engine ships in this image within the bloat
  budget — stated, not faked).
Port: AICORE_DASHBOARD_PORT or 8099. Bind: AICORE_DASHBOARD_BIND
or 127.0.0.1 (loopback default). Stdlib only.
"""
import base64, html, importlib.util, json, os, re, socket, subprocess
import sys, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("AICORE_DASHBOARD_PORT", "8099"))
BIND = os.environ.get("AICORE_DASHBOARD_BIND", "127.0.0.1")
STATE = "/var/lib/aicore"
UI_DIR = "/usr/share/aicore/dashboard-ui"
SEAT_API = "http://127.0.0.1:11435"

_spec = importlib.util.spec_from_file_location(
    "collect_image", "/usr/libexec/aicore/collect-image.py")
_col = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_col)

_cache = {"ts": 0, "status": None, "tabs": None}


def collected():
    if time.time() - _cache["ts"] > 20 or _cache["status"] is None:
        _cache["status"], _cache["tabs"] = _col.collect()
        _cache["ts"] = time.time()
        try:
            os.makedirs(os.path.join(STATE, "dashboard"), exist_ok=True)
            for name, data in (("status.json", _cache["status"]),
                               ("tabs.json", _cache["tabs"])):
                with open(os.path.join(STATE, "dashboard", name),
                          "w") as f:
                    json.dump(data, f, indent=1)
        except Exception:
            pass
    return _cache["status"], _cache["tabs"]


def load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def seat_ask(question):
    """Ask the always-seat. Returns (answer, ms, via). The seat is a
    llama-server (OpenAI-shaped API) on loopback; the CLI wrapper is
    the fallback door (web-down rule in reverse: two doors, one seat).
    Patience gradient: this call waits for the thoughtful answer;
    the UI shows its own progress state while waiting."""
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(
            SEAT_API + "/v1/chat/completions",
            data=json.dumps({
                "model": "aicore-seat",
                "messages": [{"role": "user", "content": question}],
                "max_tokens": 220, "temperature": 0.3}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as r:
            d = json.load(r)
        ans = d["choices"][0]["message"]["content"].strip()
        return ans, round((time.perf_counter() - t0) * 1000), "seat-api"
    except Exception:
        pass
    try:
        r = subprocess.run(["/usr/local/bin/aicore-seat", question],
                           capture_output=True, text=True, timeout=300)
        for ln in (r.stdout or "").splitlines():
            if ln.startswith("SEAT_ANSWER:"):
                return ln.split(":", 1)[1].strip(), \
                    round((time.perf_counter() - t0) * 1000), "seat-cli"
    except Exception:
        pass
    return None, round((time.perf_counter() - t0) * 1000), "unavailable"


# ------------------------------------------------------------------
# Browsermode5: API config (the API tab), frontier escalation,
# refusal handling, the DuckDuckGo fallback, ask deltas, planner,
# local control client, setup surface, dictation.
# ------------------------------------------------------------------
API_CFG = os.path.join(STATE, "api-config.json")
PLANNER = os.path.join(STATE, "planner.json")
CONTROL_SOCK = "/run/aicore/control.sock"

PROVIDERS = {
    "anthropic": {"label": "Anthropic (Claude)",
                  "model": "claude-sonnet-4-5"},
    "openai": {"label": "OpenAI", "model": "gpt-4o-mini"},
    "openrouter": {"label": "OpenRouter", "model": "openai/gpt-4o-mini"},
}

REFUSAL_BITS = ("i'm sorry", "i am sorry", "i can't assist",
                "i cannot assist", "i can't help with",
                "i cannot help with", "i'm not able to",
                "i am not able to", "i can't answer that",
                "i cannot answer that", "as an ai language model",
                "i don't have access to real-time",
                "i do not have access to real-time")


def is_refusal(text):
    if not text:
        return True
    t = text.strip().lower()
    if len(t) < 2:
        return True
    return any(b in t for b in REFUSAL_BITS)


def load_api_cfg():
    cfg = load_json(API_CFG, {}) or {}
    if cfg.get("provider") in PROVIDERS and cfg.get("key"):
        return cfg
    return None


def frontier_ask(question, cfg):
    """One question to the owner's chosen frontier provider.
    Returns (answer, ms) or (None, ms). The key leaves this
    machine only to the provider the owner picked, in the
    request header — the same call the provider's own docs
    describe."""
    t0 = time.perf_counter()
    prov = cfg["provider"]
    model = cfg.get("model") or PROVIDERS[prov]["model"]
    key = cfg["key"]
    try:
        if prov == "anthropic":
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=json.dumps({
                    "model": model, "max_tokens": 600,
                    "messages": [{"role": "user",
                                  "content": question}]}).encode(),
                headers={"Content-Type": "application/json",
                         "x-api-key": key,
                         "anthropic-version": "2023-06-01"})
            with urllib.request.urlopen(req, timeout=90) as r:
                d = json.load(r)
            parts = [b.get("text", "") for b in d.get("content", [])
                     if b.get("type") == "text"]
            ans = "".join(parts).strip()
        else:
            url = ("https://api.openai.com/v1/chat/completions"
                   if prov == "openai" else
                   "https://openrouter.ai/api/v1/chat/completions")
            req = urllib.request.Request(
                url,
                data=json.dumps({
                    "model": model,
                    "messages": [{"role": "user",
                                  "content": question}],
                    "max_tokens": 600}).encode(),
                headers={"Content-Type": "application/json",
                         "Authorization": "Bearer " + key})
            with urllib.request.urlopen(req, timeout=90) as r:
                d = json.load(r)
            ans = d["choices"][0]["message"]["content"].strip()
        return (ans or None), round((time.perf_counter() - t0) * 1000)
    except Exception:
        return None, round((time.perf_counter() - t0) * 1000)


def _ddg_unwrap(href):
    u = urllib.parse.urlparse(href)
    qs = urllib.parse.parse_qs(u.query)
    if "uddg" in qs:
        return qs["uddg"][0]
    return href


def ddg_search(q, limit=5):
    """DuckDuckGo fallback (Dec-5 ruling: when the seat cannot
    answer, the sourced web answer surfaces — never a
    timeout/refusal dressed as an answer). Lite endpoint first
    (the house lane's shape, and the one that answers scripted
    clients), the HTML endpoint second. Returns a list of
    {title, url, snippet}; an empty list means unreachable or
    no hits — the caller says which."""
    ua = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) "
                         "AI-Core-OS"}
    # --- lite.duckduckgo.com ---
    try:
        req = urllib.request.Request(
            "https://lite.duckduckgo.com/lite/?q=" +
            urllib.parse.quote_plus(q), headers=ua)
        with urllib.request.urlopen(req, timeout=15) as r:
            page = r.read().decode("utf-8", "replace")
        out = []
        for m in re.finditer(
                r"class='result-link'[^>]*href=\"([^\"]+)\"[^>]*>"
                r"(.*?)</a>|href=\"([^\"]+)\"[^>]*"
                r"class='result-link'[^>]*>(.*?)</a>",
                page, re.S):
            href = m.group(1) or m.group(3)
            title = re.sub(r"<[^>]+>", "",
                           m.group(2) or m.group(4) or "")
            tail = page[m.end():m.end() + 1500]
            sm = re.search(r"class='result-snippet'>(.*?)</td>",
                           tail, re.S)
            snip = (re.sub(r"<[^>]+>", "", sm.group(1)).strip()
                    if sm else "")
            out.append({"title": html.unescape(title.strip()),
                        "url": _ddg_unwrap(href),
                        "snippet": html.unescape(snip)})
            if len(out) >= limit:
                break
        if out:
            return out
    except Exception:
        pass
    # --- html.duckduckgo.com ---
    try:
        req = urllib.request.Request(
            "https://html.duckduckgo.com/html/?q=" +
            urllib.parse.quote_plus(q), headers=ua)
        with urllib.request.urlopen(req, timeout=15) as r:
            page = r.read().decode("utf-8", "replace")
    except Exception:
        return []
    out = []
    for m in re.finditer(
            r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
            page, re.S):
        href, title = m.group(1), re.sub(r"<[^>]+>", "", m.group(2))
        tail = page[m.end():m.end() + 1200]
        sm = re.search(r'class="result__snippet"[^>]*>(.*?)</a>',
                       tail, re.S)
        snip = (re.sub(r"<[^>]+>", "", sm.group(1)).strip()
                if sm else "")
        out.append({"title": html.unescape(title.strip()),
                    "url": _ddg_unwrap(href),
                    "snippet": html.unescape(snip)})
        if len(out) >= limit:
            break
    return out


def ask_delta(q, via, ms, ok, note=""):
    """Conversations land in the delta stream like loops do
    (BM4 full-scope 3.5: asks left no trace — the learning loop
    never saw them). One JSON line per ask, question truncated."""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "kind": "ask", "source": "dashboard-ask",
           "note": note or ("answered by " + via if ok else
                            "no lane answered"),
           "q": q[:200], "via": via, "ms": ms, "ok": bool(ok)}
    try:
        d = os.path.join(STATE, "deltas")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "asks.jsonl")
        with open(p, "a") as f:
            f.write(json.dumps(rec) + "\n")
        try:
            os.chmod(p, 0o664)
        except Exception:
            pass
    except Exception:
        pass
    return rec


def control_call(payload, timeout=30):
    """Talk to the root local-control helper over its unix
    socket (one JSON object per line each way)."""
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect(CONTROL_SOCK)
        s.sendall((json.dumps(payload) + "\n").encode())
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
        s.close()
        return json.loads(buf.decode() or "{}")
    except Exception as e:
        return {"ok": False,
                "error": "the local-control helper did not answer "
                         "(%s) — is aicore-control.service running?"
                         % type(e).__name__}


def ledger_change(action, summary):
    chg = {"id": "c" + time.strftime("%Y%m%d%H%M%S"),
           "action": action, "target": "this machine",
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "summary": summary, "status": "applied",
           "reverted": False, "before_ref": {}, "after_ref": {},
           "can_revert": False}
    try:
        p = os.path.join(STATE, "changes.jsonl")
        with open(p, "a") as f:
            f.write(json.dumps(chg) + "\n")
        try:
            os.chmod(p, 0o664)
        except Exception:
            pass
    except Exception:
        pass
    return chg


def index_search(q):
    idx = load_json(os.path.join(STATE, "index.json"), {}) or {}
    q = q.lower().strip()
    if not q:
        return []
    hits = []
    for e in idx.get("entries", []):
        text = (e.get("title", "") + " " + e.get("text", "")).lower()
        if all(w in text for w in q.split()):
            hits.append({"title": e.get("title"), "kind": e.get("kind"),
                         "path": e.get("path"),
                         "snippet": e.get("text", "")[:300]})
    return hits[:20]


STUB_CHANGE = {
    "ok": False,
    "error": "The change desk (snapshot -> ledger -> verify -> "
             "auto-revert) lives on the house PC. This standalone "
             "node has no change-safety backend, so edits are "
             "refused here rather than faked. On this machine, "
             "loop/tier changes run through aicore-adjust in a "
             "terminal (it snapshots loopconfig.json first)."}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, indent=1).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            try:
                with open(os.path.join(UI_DIR, "index.html"), "rb") as f:
                    return self._send(200, f.read(),
                                      "text/html; charset=utf-8")
            except OSError:
                return self._send(500, {"error": "dashboard UI missing"})
        if path == "/app.js":
            try:
                with open(os.path.join(UI_DIR, "app.js"), "rb") as f:
                    return self._send(200, f.read(),
                                      "text/javascript; charset=utf-8")
            except OSError:
                return self._send(500, {"error": "app.js missing"})
        if path == "/status.json":
            return self._send(200, collected()[0])
        if path == "/tabs.json":
            return self._send(200, collected()[1])
        if path == "/api/state":
            s, _ = collected()
            exp = ""
            try:
                exp = open(os.path.join(STATE, "expectations.md")).read()[:4000]
            except OSError:
                exp = "(expectation table not generated yet)"
            return self._send(200, {
                "service": "aicore-dashboard", "track": "arch",
                "hostname": socket.gethostname(),
                "ts": s["ts"], "expectations_md": exp,
                "ui": "real dashboard (ported base-agnostic)"})
        if path == "/api/tiers":
            _, t = collected()
            up = bool(t["seats"] and t["seats"][0].get("live"))
            seat = {"up": up, "name": "aicore-seat (this "
                                       "machine's bundled model)",
                    "model": "aicore-seat — the bundled "
                             "small model on this machine"}
            return self._send(200, {
                "ok": True, "deep": dict(seat), "quick": dict(seat),
                "auto": "quick" if up else None,
                "tiers": t["tiers"], "seats": t["seats"],
                "loopconfig": t.get("loopconfig"),
                "note": "One seat on this machine, two budgets: "
                        "quick (short answers) and deep (patient). "
                        "Both are the bundled small model — labeled "
                        "as itself, never as a bigger brain."})
        if path == "/api/gate":
            g = load_json(os.path.join(STATE, "gate-state.json"), {}) or {}
            return self._send(200, {"ok": True, "gate": g})
        if path == "/api/changes":
            recs = []
            for name in ("changes.jsonl",):
                p = os.path.join(STATE, name)
                try:
                    recs = [json.loads(ln) for ln in
                            open(p).read().strip().splitlines() if ln.strip()]
                except Exception:
                    recs = []
            return self._send(200, {"ok": True, "changes": recs,
                                    "note": "This machine's own change "
                                            "records (aicore-adjust writes "
                                            "here). The house change desk "
                                            "is on the house PC."})
        if path == "/api/actions":
            return self._send(200, {"ok": True, "prepared": [],
                "announce_where": [], "snapshot_cams": [],
                "services": [],
                "actions": [
                {"id": "audio-diag",
                 "label": "Run the audio diagnostic",
                 "target": "this machine's audio stack",
                 "machinery": "/usr/libexec/aicore/audio-diag.py — "
                              "rewrites /var/lib/aicore/audio-state.json",
                 "verify": "audio-state.json timestamp + the "
                           "named-sink verdict on the Overview tab",
                 "revert": "read-only diagnostic; nothing to revert"},
                {"id": "recollect",
                 "label": "Re-run the collectors",
                 "target": "status.json / tabs.json",
                 "machinery": "collect-image.py over this machine's "
                              "own sources",
                 "verify": "the dashboard's own refresh timestamp",
                 "revert": "collectors are read-only"},
                {"id": "house-pipes",
                 "label": "House pipes (announce, lights, snapshots)",
                 "target": "the house PC",
                 "machinery": "George's pipes on the house PC — not "
                              "present on this standalone node",
                 "verify": "n/a",
                 "revert": "n/a",
                 "guard": "Honest stub: this action does not exist "
                          "on this machine and the button runs "
                          "nothing."}]})
        if path == "/api/control":
            s, _ = collected()
            return self._send(200, {
                "ok": True, "devices": {}, "reminders": [],
                "automations": [], "timers": [], "seats_params": [],
                "services": s["services"],
                "propose_only": [
                    {"what": "House device control (lights, climate, "
                             "media via Home Assistant)",
                     "why": "Home Assistant lives on the house PC. "
                            "This standalone node has no HA backend, "
                            "so device control is propose-only here "
                            "— stated, not faked."},
                    {"what": "This machine's own devices + units",
                     "why": "Speakers, microphone, camera and "
                            "the seat/loop units ARE controlled "
                            "from this tab's This-machine section "
                            "(browsermode5) — those run through "
                            "the local-control helper. Other "
                            "systemd units stay terminal work."}]})
        if path == "/api/personalize":
            return self._send(200, {"ok": True, "knobs": {},
                                    "note": "No personalizer on this "
                                            "standalone node yet. "
                                            "Frontier provider keys "
                                            "live on the API tab."})
        if path == "/api/apiconfig":
            cfg = load_json(API_CFG, {}) or {}
            return self._send(200, {
                "ok": True,
                "provider": cfg.get("provider"),
                "model": cfg.get("model") or "",
                "key_present": bool(cfg.get("key")),
                "providers": {k: {"label": v["label"],
                                  "model": v["model"]}
                              for k, v in PROVIDERS.items()},
                "note": "The key is stored on this machine only "
                        "(/var/lib/aicore/api-config.json, mode "
                        "0600) and is never sent back to this "
                        "page — only whether one is set."})
        if path == "/api/planner":
            pl = load_json(PLANNER, {}) or {}
            return self._send(200, {
                "ok": True,
                "events": pl.get("events", []),
                "reminders": pl.get("reminders", []),
                "note": "This machine's local calendar + "
                        "reminders (planner.json) — nothing "
                        "leaves this box."})
        if path == "/api/local/state":
            audio = load_json(os.path.join(STATE,
                                           "audio-state.json"),
                              {}) or {}
            live = control_call({"action": "state"}, timeout=10)
            cams = sorted(__import__("glob").glob("/dev/video*"))
            return self._send(200, {
                "ok": True,
                "speakers": {
                    "sink_name": next(
                        (n for n in audio.get("sinks", [])
                         if "dummy" not in n.lower()), None),
                    "verdict": audio.get("verdict"),
                    "dummy_only": audio.get("dummy_only"),
                    "volume": live.get("volume"),
                    "muted": live.get("muted")},
                "mic": {"muted": live.get("mic_muted")},
                "camera": {"devices": cams,
                           "captures_dir":
                               os.path.join(STATE, "captures")},
                "helper": live,
                "services": collected()[0]["services"]})
        if path == "/api/setup":
            setup = load_json(os.path.join(STATE,
                                           "setup-record.json"),
                              {}) or {}
            audio = load_json(os.path.join(STATE,
                                           "audio-state.json"),
                              {}) or {}
            if audio.get("named_sink"):
                _named = next(
                    (n for n in audio.get("sinks", [])
                     if "dummy" not in n.lower()), "the named sink")
                audio_plain = ("Your speakers work — the sound "
                               "device is \"%s\"." % _named)
            elif audio.get("dummy_only"):
                audio_plain = ("No speaker device answered on "
                               "this machine — the sound system "
                               "only has a dummy output. The "
                               "per-boot diagnostic record is in "
                               "audio-state.json (card, firmware "
                               "and driver lines) if you want the "
                               "stage that failed.")
            else:
                audio_plain = ("The audio diagnostic has not "
                               "recorded a verdict yet on this "
                               "boot.")
            cfg = load_json(API_CFG, {}) or {}
            return self._send(200, {
                "ok": True,
                "hostname": socket.gethostname(),
                "paths": {
                    "state_dir": STATE,
                    "loopconfig": os.path.join(STATE,
                                               "loopconfig.json"),
                    "setup_record": os.path.join(
                        STATE, "setup-record.json"),
                    "deltas_dir": os.path.join(STATE, "deltas"),
                    "captures_dir": os.path.join(STATE,
                                                 "captures"),
                    "harness_home": "~/aicore-harness (your "
                                    "copy of the Herdr window)",
                    "api_config": API_CFG + " (mode 0600; the "
                                  "key itself is never shown)",
                    "dashboard_ui": UI_DIR},
                "setup_record": {
                    "overall_pass": setup.get("overall_pass"),
                    "checks": [{"name": c.get("name"),
                                "pass": c.get("pass")}
                               for c in setup.get("checks", [])]},
                "audio_verdict": audio_plain,
                "audio": {"named_sink": audio.get("named_sink"),
                          "dummy_only": audio.get("dummy_only"),
                          "verdict": audio.get("verdict")},
                "network_tier": load_json(
                    os.path.join(STATE, "network-tier.json"), {}),
                "kernel_update": load_json(
                    os.path.join(STATE,
                                 "kernel-update-state.json"), {}),
                "seat_choice": load_json(
                    os.path.join(STATE, "seat-choice.json"), {}),
                "api": {"provider": cfg.get("provider"),
                        "key_present": bool(cfg.get("key"))},
                "loopconfig_present": os.path.exists(
                    os.path.join(STATE, "loopconfig.json"))})
        if path == "/api/helper":
            return self._send(200, {"ok": True,
                                    "helper": "aicore dashboard "
                                              "(in-image backend)"})
        if path.startswith("/api/"):
            return self._send(404, {"ok": False,
                                    "error": "no such endpoint on this "
                                             "machine's backend"})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?")[0]
        body = self._body()
        if path == "/api/ask":
            q = (body.get("text") or body.get("question") or
                 body.get("q") or "").strip()
            if not q:
                return self._send(400, {"ok": False,
                                        "error": "empty question"})
            tier = (body.get("tier") or "auto").lower()
            cfg = load_api_cfg()
            notes = []
            ans = None
            via = "unavailable"
            label = ""
            ms = 0
            # Deep tier with an owner key goes frontier-first;
            # everything else starts at the local seat (the
            # floor). A REFUSAL from any lane escalates — it is
            # never shipped as an ok answer (BM4 §6).
            if tier == "deep" and cfg:
                ans, ms = frontier_ask(q, cfg)
                if ans and not is_refusal(ans):
                    via = "frontier-api"
                    label = ("frontier API — %s (your key, deep "
                             "tier)" % PROVIDERS[cfg["provider"]]
                             ["label"])
                else:
                    notes.append("the frontier API did not "
                                 "answer; trying the local seat")
                    ans = None
            if ans is None:
                ans, ms, svia = seat_ask(q)
                if ans and not is_refusal(ans):
                    via = svia
                    label = ("seat (this machine's bundled small "
                             "model)")
                elif ans and is_refusal(ans):
                    notes.append("the seat declined that one — "
                                 "escalating instead of shipping "
                                 "the refusal")
                    ans = None
            if ans is None and cfg and via != "frontier-api":
                ans, fms = frontier_ask(q, cfg)
                ms += fms
                if ans and not is_refusal(ans):
                    via = "frontier-api"
                    label = ("frontier API — %s (your key; the "
                             "seat could not answer)" %
                             PROVIDERS[cfg["provider"]]["label"])
                else:
                    ans = None
            if ans is None:
                hits = ddg_search(q)
                if hits:
                    lines = ["From the web (DuckDuckGo) — the "
                             "local seat could not answer that "
                             "one:"]
                    for h in hits[:3]:
                        lines.append("• %s — %s (%s)" %
                                     (h["title"], h["snippet"],
                                      h["url"]))
                    ans = "\n".join(lines)
                    via = "web-ddg"
                    label = ("web search — DuckDuckGo (seat "
                             "could not answer)")
                    notes.append("sourced from the web fallback; "
                                 "the seat stays the floor for "
                                 "what it can answer")
            if ans is None:
                ask_delta(q, via, ms, False)
                return self._send(200, {
                    "ok": False,
                    "answer": "Nothing on this machine could "
                              "answer that right now: the seat "
                              "declined or is down, the frontier "
                              "lane (API tab) did not answer, "
                              "and the web fallback found nothing "
                              "reachable. The floor still "
                              "answers: aicore-floor status in "
                              "a terminal.",
                    "tier_label": "no lane answered",
                    "seconds": round(ms / 1000, 1),
                    "notes": notes + ["honest soft-fail — a "
                                      "refusal is never dressed "
                                      "as an answer"]})
            ask_delta(q, via, ms, True)
            return self._send(200, {
                "ok": True, "answer": ans, "tier_label": label,
                "seconds": round(ms / 1000, 1), "ms": ms,
                "via": via,
                "notes": notes or ["answered by " + label]})
        if path == "/api/apiconfig":
            prov = (body.get("provider") or "").lower()
            if prov not in PROVIDERS:
                return self._send(200, {
                    "ok": False,
                    "error": "provider must be one of: " +
                             ", ".join(sorted(PROVIDERS))})
            if body.get("clear"):
                try:
                    os.unlink(API_CFG)
                except OSError:
                    pass
                ledger_change("api-config",
                              "frontier API key removed (API tab)")
                return self._send(200, {
                    "ok": True, "provider": None,
                    "key_present": False})
            key = (body.get("key") or "").strip()
            old = load_json(API_CFG, {}) or {}
            if not key and old.get("provider") == prov:
                key = old.get("key", "")
            if not key:
                return self._send(200, {
                    "ok": False,
                    "error": "paste your API key — it is stored "
                             "on this machine only, mode 0600"})
            rec = {"provider": prov, "key": key,
                   "model": (body.get("model") or "").strip(),
                   "set": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
            fd = os.open(API_CFG,
                         os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
                         0o600)
            with os.fdopen(fd, "w") as f:
                json.dump(rec, f, indent=1)
            os.chmod(API_CFG, 0o600)
            ledger_change("api-config",
                          "frontier provider set to %s (API tab); "
                          "key stored 0600, value not ledgered"
                          % prov)
            return self._send(200, {"ok": True, "provider": prov,
                                    "model": rec["model"],
                                    "key_present": True})
        if path == "/api/planner":
            pl = load_json(PLANNER, {}) or {"events": [],
                                            "reminders": []}
            act = body.get("action") or ""
            nid = str(int(time.time() * 1000))
            if act == "add_event":
                if not body.get("date") or not body.get("title"):
                    return self._send(200, {
                        "ok": False,
                        "error": "an event needs a date and a "
                                 "title"})
                pl.setdefault("events", []).append({
                    "id": nid, "date": body["date"],
                    "title": str(body["title"])[:120],
                    "note": str(body.get("note") or "")[:300]})
            elif act == "add_reminder":
                if not body.get("text"):
                    return self._send(200, {
                        "ok": False,
                        "error": "a reminder needs text"})
                pl.setdefault("reminders", []).append({
                    "id": nid, "text": str(body["text"])[:200],
                    "due": str(body.get("due") or ""),
                    "done": False})
            elif act == "done_reminder":
                for r in pl.get("reminders", []):
                    if r.get("id") == body.get("id"):
                        r["done"] = True
            elif act == "delete":
                pl["events"] = [e for e in pl.get("events", [])
                                if e.get("id") != body.get("id")]
                pl["reminders"] = [
                    r for r in pl.get("reminders", [])
                    if r.get("id") != body.get("id")]
            else:
                return self._send(200, {"ok": False,
                                        "error": "unknown planner "
                                                 "action"})
            with open(PLANNER, "w") as f:
                json.dump(pl, f, indent=1)
            try:
                os.chmod(PLANNER, 0o664)
            except Exception:
                pass
            return self._send(200, {"ok": True,
                                    "events": pl.get("events", []),
                                    "reminders":
                                        pl.get("reminders", [])})
        if path == "/api/local/control":
            payload = {"action": body.get("action") or "",
                       "value": body.get("value"),
                       "target": body.get("target"),
                       "unit": body.get("unit")}
            r = control_call(payload)
            if r.get("ok"):
                ledger_change("local-control",
                              r.get("summary") or
                              ("local control: " +
                               str(payload["action"])))
            return self._send(200, r)
        if path == "/api/dictate":
            cfg = load_api_cfg()
            if not cfg or cfg["provider"] != "openai":
                return self._send(200, {
                    "ok": False,
                    "error": "Dictation needs an OpenAI key on "
                             "the API tab (it transcribes with "
                             "that provider's speech-to-text). "
                             "No offline speech-to-text engine "
                             "ships in this image: none is "
                             "packaged for this base within the "
                             "size budget — a named gap, not a "
                             "silent one. The audio loop's "
                             "queued transcription mode says the "
                             "same on its face."})
            try:
                raw = base64.b64decode(body.get("audio_b64")
                                       or "")
            except Exception:
                raw = b""
            if not raw:
                return self._send(200, {"ok": False,
                                        "error": "no audio "
                                                 "received"})
            boundary = "aicore-dictate-boundary"
            mp = (("--" + boundary + "\r\n"
                   'Content-Disposition: form-data; '
                   'name="model"\r\n\r\nwhisper-1\r\n'
                   "--" + boundary + "\r\n"
                   'Content-Disposition: form-data; '
                   'name="file"; filename="dictation.webm"\r\n'
                   "Content-Type: audio/webm\r\n\r\n").encode()
                  + raw + ("\r\n--" + boundary + "--\r\n").encode())
            try:
                req = urllib.request.Request(
                    "https://api.openai.com/v1/audio/"
                    "transcriptions", data=mp,
                    headers={"Authorization": "Bearer "
                                            + cfg["key"],
                             "Content-Type": "multipart/"
                             "form-data; boundary=" + boundary})
                with urllib.request.urlopen(req, timeout=90) as r:
                    d = json.load(r)
                return self._send(200, {"ok": True,
                                        "text": d.get("text",
                                                      "")})
            except Exception as e:
                return self._send(200, {
                    "ok": False,
                    "error": "the transcription call failed "
                             "(%s) — check the key and the "
                             "network" % type(e).__name__})
        if path == "/api/search":
            q = str(body.get("query") or body.get("q") or "")
            hits = [{"title": h["title"], "url": h["path"],
                     "snippet": h["snippet"]}
                    for h in index_search(q)]
            return self._send(200, {"ok": True, "results": hits,
                                    "note": "this machine's crawl "
                                            "index — no web lane on "
                                            "this node"})
        if path == "/api/semantic":
            q = str(body.get("query") or body.get("q") or "")
            idx = load_json(os.path.join(STATE, "index.json"),
                            {}) or {}
            hits = [{"source": h["kind"], "ts": idx.get("built"),
                     "ref": h["path"], "text": h["snippet"],
                     "score": "index",
                     "links": {"engram": [], "glossary": [],
                               "tables": []}}
                    for h in index_search(q)]
            return self._send(200, {
                "ok": True, "results": hits,
                "store": "this machine's crawl index",
                "stats": {"records_total":
                          len(idx.get("entries", []))},
                "note": "Keyword index over this machine's own "
                        "records (census, registry, glossary, "
                        "guidance corpus) — built after model "
                        "sizing, per the crawl order."})
        if path == "/api/onesearch":
            q = str(body.get("query") or body.get("q") or "")
            hits = [{"title": h["title"], "url": h["path"],
                     "snippet": h["snippet"]}
                    for h in index_search(q)]
            web = ddg_search(q) if q else []
            return self._send(200, {
                "ok": True,
                "local": {"ok": True, "results": hits},
                "web": {"ok": bool(web), "results": web,
                        "note": "DuckDuckGo web lane — live when "
                                "the network reaches it; empty "
                                "here means unreachable or no "
                                "hits, never faked"},
                "note": "one-bar: this machine's crawl index + "
                        "the DuckDuckGo web lane"})
        if path == "/api/action/run":
            act = body.get("action") or body.get("id") or ""
            if act in ("audio-diag", "recollect"):
                if act == "audio-diag":
                    subprocess.run(["/usr/bin/python3",
                                    "/usr/libexec/aicore/audio-diag.py"],
                                   capture_output=True, timeout=60)
                _cache["ts"] = 0
                collected()
                chg = {"id": "c" + time.strftime("%Y%m%d%H%M%S"),
                       "action": act, "target": "this machine",
                       "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                       "summary": ("audio diagnostic re-run"
                                   if act == "audio-diag" else
                                   "collectors re-run"),
                       "status": "applied", "reverted": False,
                       "before_ref": {}, "after_ref": {},
                       "can_revert": False}
                try:
                    with open(os.path.join(STATE, "changes.jsonl"),
                              "a") as f:
                        f.write(json.dumps(chg) + "\n")
                except Exception:
                    pass
                return self._send(200, {"ok": True, "change": chg})
            return self._send(200, {
                "ok": False,
                "error": "That action lives on the house PC's pipes; "
                         "this standalone node cannot run it and "
                         "will not pretend to."})
        if path.startswith("/api/change/") or \
                path in ("/api/control/run", "/api/gate/edit",
                         "/api/personalize/knob",
                         "/api/personalize/bank",
                         "/api/personalize/item",
                         "/api/personalize/gateway"):
            return self._send(200, STUB_CHANGE)
        return self._send(404, {"ok": False, "error": "not found"})


if __name__ == "__main__":
    ThreadingHTTPServer((BIND, PORT), H).serve_forever()
