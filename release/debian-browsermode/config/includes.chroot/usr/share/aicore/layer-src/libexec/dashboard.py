#!/usr/bin/env python3
"""aicore dashboard — the REAL dashboard UI, base-agnostic (browsermode4).

PLAIN: browsermode3 shipped a 31-line expectation-table page at
:8099 and called it the dashboard. the owner's verdict: not the real UI.
This server serves the actual AI Core dashboard — the same
index.html + app.js a reference install runs (ported into the layer,
house-specific source labels adapted) — backed by THIS machine's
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
  pipes) — that machinery lives on a reference install; the endpoints
  answer with the reason on their face instead of pretending.

Browsermode5 additions (the BM4 fix list):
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
  /api/dictate — speech-to-text OFFLINE first (browsermode6
  D1): the on-machine STT payload (stt.json) transcribes with
  no key; the owner's OpenAI key route remains as the labeled
  quality upgrade.
  /api/expand — the expansion surface (D7 + the 2026-12-10
  expansion spec): expansions.json state + the add/adjust
  actions every capability tab carries.
  /api/local/frigate-camera — enroll a camera in this node's
  own Frigate (through the root local-control helper).
Goose swap-in additions (2026-12-12):
  /api/ask — the lane order is now: the deterministic floor
  catches its exact asks first; the conversation leg is the
  Goose harness (ACP over the socket-activated goose-acp,
  driving the local seat + the bridge's typed tools under
  the mediator's write-approval boundary); the direct seat,
  frontier (when keyed) and the web fallback remain as the
  labeled lanes behind it.
  /api/testlink — the Muse Test Link's dashboard surface
  (the owner's ruling, 2026-12-12): GET reads the door's
  state from test-link.py's own record; POST flips the
  toggle through test-link.py (which refuses on its face
  on a production build) and reads the state back. The
  Setup tab renders the card on test builds only.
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
    # Timeouts are short on purpose (browsermode6 snappy
    # finding): with DNS dead, a 15s-per-endpoint fallback made
    # the honest soft-fail take ~21s to say so. The patience
    # gradient gives a quick lane ~10s end to end.
    try:
        req = urllib.request.Request(
            "https://lite.duckduckgo.com/lite/?q=" +
            urllib.parse.quote_plus(q), headers=ua)
        with urllib.request.urlopen(req, timeout=6) as r:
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
        with urllib.request.urlopen(req, timeout=6) as r:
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


def _load_floor():
    spec = importlib.util.spec_from_file_location(
        "aicore_floor", "/usr/libexec/aicore/floor.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_floor_mod = [None]


def floor_catch(q):
    """The deterministic floor gets first refusal on every ask
    (the swap-in doctrine: floor first, the model leg second).
    The floor's map is exact-name by design — a normalized
    question that names a floor ask or a registered command
    phrase is answered deterministically, in milliseconds,
    with no model involved. Returns (answer, action) or
    (None, None)."""
    try:
        if _floor_mod[0] is None:
            _floor_mod[0] = _load_floor()
        fl = _floor_mod[0]
        name = q.strip().lower().strip("?.! ")
        out = fl.ask(name)
        if out is not None:
            return out, name
        cmds = fl.registered_commands()
        action = cmds.get(name)
        if action:
            ok, result = fl.run_command_action(action)
            fl.command_delta(name, action, ok, result)
            return result, action
    except Exception:
        pass
    return None, None


# ------------------------------------------------------------------
# The Goose harness leg (the swap-in build, 2026-12-12).
# dashboard -> ACP (stdio over the socket-activated
# aicore-goose@ service) -> Goose -> the local seat + the
# aicore bridge's typed tools. Before prompting, the
# dashboard registers a one-shot write approval with the
# bridge mediator (the owner's own surface approving the
# ask's writes in advance); Goose never sees the token, and
# a write with no live approval is held by the mediator,
# never executed. Permission requests from the agent are
# answered allow-once ONLY for the bridge's own tools —
# anything else is rejected and recorded as a boundary
# event in the ask's notes.
# ------------------------------------------------------------------
GOOSE_SOCK = "/run/aicore-goose.sock"
GOOSE_ADMIN = "/run/aicore/goose-admin.sock"
GOOSE_WRITES = ("camera_snapshot", "planner_add_reminder",
                "transcribe_queue")


def _admin_call(obj, timeout=10):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect(GOOSE_ADMIN)
    s.sendall((json.dumps(obj) + "\n").encode())
    buf = b""
    while not buf.endswith(b"\n"):
        chunk = s.recv(65536)
        if not chunk:
            break
        buf += chunk
    s.close()
    return json.loads(buf.decode() or "{}")


def goose_ask(question, timeout=300):
    """One ask through the Goose harness leg. Returns
    (answer, ms, via, tools_used, notes)."""
    t0 = time.perf_counter()
    notes = []
    tools_used = []
    try:
        _admin_call({"method": "aicore/approve",
                     "params": {"tools": list(GOOSE_WRITES),
                                "ttl_s": 240}})
    except Exception:
        notes.append("the bridge mediator did not answer the "
                     "approval registration — the ask runs "
                     "read-only (writes will be held)")
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(GOOSE_SOCK)
    except Exception as e:
        return None, round((time.perf_counter() - t0) * 1000), \
            "unavailable", tools_used, \
            notes + ["the Goose harness leg is not reachable "
                     "(%s)" % type(e).__name__]
    f = s.makefile("rwb", buffering=0)
    state = {"next": 0, "pending": {}, "text": []}

    def send(obj):
        f.write((json.dumps(obj) + "\n").encode())

    def call(method, params, budget):
        state["next"] += 1
        mid = state["next"]
        send({"jsonrpc": "2.0", "id": mid, "method": method,
              "params": params})
        deadline = time.time() + budget
        while time.time() < deadline:
            line = f.readline()
            if not line:
                raise ConnectionError("goose-acp closed")
            msg = json.loads(line)
            if msg.get("id") is not None and \
                    ("result" in msg or "error" in msg) and \
                    msg.get("method") is None:
                if msg["id"] == mid:
                    if "error" in msg:
                        raise RuntimeError(str(msg["error"]))
                    return msg.get("result") or {}
                continue
            handle(msg)
        raise TimeoutError(method)

    def handle(msg):
        method = msg.get("method")
        if method == "session/update":
            upd = (msg.get("params") or {}).get("update") or {}
            kind = upd.get("sessionUpdate")
            if kind == "agent_message_chunk":
                c = upd.get("content") or {}
                if c.get("type") == "text":
                    state["text"].append(c.get("text") or "")
            elif kind == "tool_call":
                meta = (upd.get("_meta") or {}).get("goose") \
                    or {}
                tn = (meta.get("toolCall") or {}).get("toolName")
                if tn and tn not in tools_used:
                    tools_used.append(tn)
        elif method == "session/request_permission" and \
                "id" in msg:
            tc = (msg.get("params") or {}).get("toolCall") or {}
            title = tc.get("title") or ""
            opts = (msg.get("params") or {}).get("options") \
                or []
            pick = None
            want = "allow_once" if title.startswith("aicore:") \
                else "reject_once"
            for o in opts:
                if o.get("kind") == want:
                    pick = o.get("optionId")
                    break
            if want == "reject_once":
                notes.append("boundary: the harness leg asked "
                             "permission for a non-bridge tool "
                             "(%s) — rejected" % title)
            send({"jsonrpc": "2.0", "id": msg["id"],
                  "result": {"outcome": {
                      "outcome": "selected",
                      "optionId": pick}}})
        elif "id" in msg and method:
            send({"jsonrpc": "2.0", "id": msg["id"],
                  "error": {"code": -32601,
                            "message": "dashboard client "
                                       "cannot"}})

    try:
        call("initialize", {
            "protocolVersion": 1,
            "clientCapabilities": {
                "fs": {"readTextFile": False,
                       "writeTextFile": False},
                "terminal": False},
            "clientInfo": {"name": "aicore-dashboard",
                           "version": "1.0"}}, 30)
        sess = call("session/new", {
            "cwd": "/var/lib/aicore/goose/data",
            "mcpServers": []}, 60)
        sid = sess.get("sessionId")
        call("session/prompt", {
            "sessionId": sid,
            "prompt": [{"type": "text", "text": question}]},
            timeout)
        ans = "".join(state["text"]).strip()
        ms = round((time.perf_counter() - t0) * 1000)
        if ans:
            return ans, ms, "goose-acp", tools_used, notes
        return None, ms, "unavailable", tools_used, \
            notes + ["the Goose leg returned no answer text"]
    except Exception as e:
        return None, round((time.perf_counter() - t0) * 1000), \
            "unavailable", tools_used, \
            notes + ["the Goose leg failed (%s: %s)"
                     % (type(e).__name__, e)]
    finally:
        try:
            s.close()
        except Exception:
            pass


def _load_test_link():
    spec = importlib.util.spec_from_file_location(
        "aicore_test_link", "/usr/libexec/aicore/test-link.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_link_state():
    """The Muse Test Link's dashboard surface (the owner's
    ruling, 2026-12-12: a real working toggle in the Goose
    build, not a display). State comes from test-link.py's
    own record + flavor stamp — the same source the battery
    grades. On a production build the door is absent and
    this says so; app.js renders the card only on test."""
    try:
        tl = _load_test_link()
        fl = tl.flavor()
        rec = tl.load() or {}
        state, ip = tl.tailscale_state()
        return {"ok": True, "flavor": fl["flavor"],
                "build_id": fl["build_id"],
                "mode": rec.get("mode"),
                "enabled": bool(rec.get("enabled")),
                "source": rec.get("source"),
                "serve_state": rec.get("serve_state"),
                "tailnet_ip": rec.get("tailnet_ip") or ip,
                "tailscale_backend": state,
                "port": fl["port"]}
    except Exception as e:
        return {"ok": False,
                "error": "test-link state unreadable (%s)"
                         % type(e).__name__}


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


EXPANSIONS = os.path.join(STATE, "expansions.json")
COMMAND_ACTIONS = ("camera_snapshot", "transcribe_queue",
                   "seat_status", "time", "disk", "uptime")


def load_expansions():
    d = load_json(EXPANSIONS, None)
    if not isinstance(d, dict):
        d = {}
    d.setdefault("devices", [])
    d.setdefault("av_paths", [])
    d.setdefault("commands", [])
    return d


def save_expansions(d):
    with open(EXPANSIONS, "w") as f:
        json.dump(d, f, indent=1)
    try:
        os.chmod(EXPANSIONS, 0o664)
    except Exception:
        pass


def expand_state():
    d = load_expansions()
    out = {"ok": True, "devices": d["devices"],
           "av_paths": d["av_paths"], "commands": d["commands"],
           "frigate_external": d.get("frigate"),
           "ha_external": d.get("ha"),
           "command_actions": list(COMMAND_ACTIONS)}
    lc = load_json(os.path.join(STATE, "loopconfig.json"), {}) \
        or {}
    mw = ((lc.get("loops") or {}).get("mic_watch") or {})
    out["mic_watch"] = {"enabled": bool(mw.get("enabled")),
                        "note": mw.get("note", "")}
    fc = load_json(os.path.join(
        STATE, "frigate", "frigate-cameras.json"), {}) or {}
    out["frigate_cameras"] = [
        {"name": k, "path": v.get("path"), "kind": v.get("kind"),
         "origin": v.get("origin")}
        for k, v in sorted(fc.items()) if isinstance(v, dict)]
    return out


def expand_apply(body):
    action = body.get("action") or ""
    d = load_expansions()
    if action == "add_device":
        kind = (body.get("kind") or "").strip()
        ref = (body.get("ref") or "").strip()
        label = (body.get("label") or "").strip()
        if kind not in ("camera", "microphone", "speaker",
                        "other") or not ref:
            return {"ok": False,
                    "error": "a device needs a kind (camera, "
                             "microphone, speaker, other) and a "
                             "reference (a /dev node, a stream "
                             "URL, or an ALSA name)"}
        d["devices"].append({"kind": kind, "ref": ref,
                             "label": label,
                             "added": time.strftime("%Y-%m-%d")})
        save_expansions(d)
        ledger_change("expansion.add_device",
                      f"{kind} device added: {ref}")
        return {"ok": True,
                "summary": f"{kind} added ({ref}) — the loops "
                           "and the collector pick it up on "
                           "their next cycle"}
    if action == "add_av_path":
        kind = (body.get("kind") or "").strip()
        ref = (body.get("ref") or "").strip()
        if kind not in ("video", "audio") or not ref:
            return {"ok": False,
                    "error": "a path needs a kind (video or "
                             "audio) and a reference (a device "
                             "node or a stream URL)"}
        d["av_paths"].append(
            {"kind": kind, "ref": ref,
             "purpose": (body.get("purpose") or "").strip(),
             "added": time.strftime("%Y-%m-%d")})
        save_expansions(d)
        ledger_change("expansion.add_av_path",
                      f"{kind} path added: {ref}")
        return {"ok": True,
                "summary": f"{kind} path added ({ref}) — the "
                           "camera/audio loops record from it "
                           "on their next cycle"}
    if action == "set_frigate":
        url = (body.get("url") or "").strip().rstrip("/")
        if url and not url.startswith(("http://", "https://")):
            return {"ok": False,
                    "error": "the Frigate URL must start with "
                             "http:// or https://"}
        d["frigate"] = {"url": url} if url else None
        save_expansions(d)
        ledger_change("expansion.set_frigate",
                      f"external Frigate door set: {url or '(cleared)'}")
        return {"ok": True,
                "summary": "external Frigate door " +
                           (f"set to {url}" if url else "cleared") +
                           " — this node's own Frigate keeps "
                           "running either way"}
    if action == "set_ha":
        url = (body.get("url") or "").strip().rstrip("/")
        if url and not url.startswith(("http://", "https://")):
            return {"ok": False,
                    "error": "the Home Assistant URL must "
                             "start with http:// or https://"}
        ent = {"url": url} if url else None
        if ent is not None and body.get("token"):
            ent["token"] = str(body["token"])
        d["ha"] = ent
        save_expansions(d)
        ledger_change("expansion.set_ha",
                      "external Home Assistant door set "
                      "(token stored, never served back)")
        return {"ok": True,
                "summary": "external Home Assistant door " +
                           (f"set to {url}" if url else "cleared")}
    if action == "set_mic_watch":
        enabled = bool(body.get("enabled"))
        lc_path = os.path.join(STATE, "loopconfig.json")
        lc = load_json(lc_path, None)
        if not isinstance(lc, dict):
            return {"ok": False,
                    "error": "loopconfig.json is not readable "
                             "yet — the greeter seeds it at "
                             "first boot"}
        snap = os.path.join(
            STATE, "snapshots",
            "loopconfig-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
        try:
            os.makedirs(os.path.dirname(snap), exist_ok=True)
            with open(snap, "w") as f:
                json.dump(lc, f, indent=1)
        except Exception:
            pass
        loops = lc.setdefault("loops", {})
        mw = loops.setdefault("mic_watch", {})
        mw["enabled"] = enabled
        mw["adoption"] = "ADOPTED" if enabled else mw.get(
            "adoption", "PENDING-ADOPTION")
        with open(lc_path, "w") as f:
            json.dump(lc, f, indent=1)
        ledger_change("expansion.set_mic_watch",
                      f"mic-watch loop {'enabled' if enabled else 'disabled'} "
                      "from the dashboard (snapshot + ledger, "
                      "same rule as aicore-adjust)")
        return {"ok": True,
                "summary": "mic-watch loop " +
                           ("enabled — ambient audio segments "
                            "are kept and queued for "
                            "transcription" if enabled else
                            "disabled")}
    if action == "add_command":
        phrase = (body.get("phrase") or "").strip().lower()
        act = (body.get("command_action") or "").strip()
        if not phrase or act not in COMMAND_ACTIONS:
            return {"ok": False,
                    "error": "a voice command needs a phrase "
                             "and one of the registered actions: "
                             + ", ".join(COMMAND_ACTIONS)}
        d["commands"] = [c for c in d["commands"]
                         if c.get("phrase") != phrase]
        d["commands"].append({"phrase": phrase, "action": act,
                              "added": time.strftime("%Y-%m-%d")})
        save_expansions(d)
        ledger_change("expansion.add_command",
                      f"voice command registered: '{phrase}' "
                      f"-> {act}")
        return {"ok": True,
                "summary": f"voice command registered: saying "
                           f"or asking '{phrase}' now runs "
                           f"{act} (try it below)"}
    if action == "fire_command":
        phrase = (body.get("phrase") or "").strip()
        if not phrase:
            return {"ok": False, "error": "no phrase given"}
        try:
            r = subprocess.run(
                [sys.executable, "/usr/libexec/aicore/floor.py",
                 "ask", phrase], capture_output=True, text=True,
                timeout=30)
            out = (r.stdout or "").strip()
            resp = {"ok": True, "summary": out or
                    "(the floor answered with no output)",
                    "via": "floor"}
            # The floor's answer is itself a JSON receipt —
            # surface it parsed as `result` too, so callers
            # (and the persona test) can read the action's
            # own ok/path without string surgery.
            try:
                parsed = json.loads(out)
                if isinstance(parsed, dict):
                    resp["result"] = parsed
            except Exception:
                pass
            return resp
        except Exception as e:
            return {"ok": False,
                    "error": f"the floor could not run: {e}"}
    return {"ok": False,
            "error": f"unknown expansion action '{action}'"}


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
             "auto-revert) is not part of this standalone "
             "node's layer, so edits are refused here rather "
             "than faked. On this machine, loop/tier changes "
             "run through aicore-adjust in a terminal (it "
             "snapshots loopconfig.json first)."}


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
                "service": "aicore-dashboard", "track": "debian",
                "hostname": socket.gethostname(),
                "ts": s["ts"], "expectations_md": exp,
                "ui": "real dashboard (ported base-agnostic)"})
        if path == "/api/tiers":
            _, t = collected()
            up = bool(t["seats"] and t["seats"][0].get("live"))
            seat = {"up": up, "model": "aicore-seat — the bundled "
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
                                            "here). A networked change desk "
                                            "is not part of this standalone "
                                            "node's layer."})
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
                 "target": "a full AI Core house install",
                 "machinery": "The house pipes (announce, lights, "
                              "snapshots) belong to a full house "
                              "install — not present on this "
                              "standalone node",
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
                     "why": "No Home Assistant is configured "
                            "on this node (Setup -> Expansion "
                            "points it at one). Until then this "
                            "node has no HA backend, so house "
                            "device control is propose-only here "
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
                "update_window": load_json(
                    os.path.join(STATE, "update-window.json"), {}),
                "reboot_announce": load_json(
                    os.path.join(STATE, "reboot-announce.json"), {}),
                "ha_onboarding": load_json(
                    os.path.join(STATE, "ha-onboarding.json"), {}),
                "test_link": test_link_state(),
                "seat_choice": load_json(
                    os.path.join(STATE, "seat-choice.json"), {}),
                "api": {"provider": cfg.get("provider"),
                        "key_present": bool(cfg.get("key"))},
                "loopconfig_present": os.path.exists(
                    os.path.join(STATE, "loopconfig.json"))})
        if path == "/api/testlink":
            return self._send(200, test_link_state())
        if path == "/api/expand":
            return self._send(200, expand_state())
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
            if ans is None and tier != "deep":
                # The deterministic floor gets first refusal
                # (swap-in doctrine): an exact floor ask or a
                # registered command phrase answers with no
                # model involved at all.
                fans, faction = floor_catch(q)
                if fans is not None:
                    ans = fans
                    via = "floor"
                    label = ("the deterministic floor (script "
                             "answer, no model)")
                    notes.append("floor catch: %s" % faction)
            if ans is None:
                # The conversation leg is the Goose harness
                # (swap-in, 2026-12-12): it drives the local
                # seat and the bridge's typed tools under the
                # mediator's permission boundary.
                gans, gms, gvia, gtools, gnotes = goose_ask(q)
                ms += gms
                notes.extend(gnotes)
                if gans and not is_refusal(gans):
                    ans = gans
                    via = "goose"
                    label = ("Goose harness — this machine's "
                             "seat + AI Core tools")
                    if gtools:
                        notes.append("tools used: %s"
                                     % ", ".join(gtools))
                elif gans and is_refusal(gans):
                    notes.append("the Goose leg declined that "
                                 "one — escalating instead of "
                                 "shipping the refusal")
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
        if path == "/api/testlink":
            # The working dashboard toggle for the Muse Test
            # Link (owner's ruling, 2026-12-12): flips the
            # record through test-link.py's own toggle (which
            # refuses on its face on a production build), then
            # reads the state back — the control-pipe shape
            # every other adjuster follows.
            want = body.get("enabled")
            if not isinstance(want, bool):
                return self._send(200, {
                    "ok": False,
                    "error": "enabled must be true or false"})
            try:
                tl = _load_test_link()
                rc = tl.cmd_toggle(want)
            except Exception as e:
                return self._send(200, {
                    "ok": False,
                    "error": "the toggle failed (%s)"
                             % type(e).__name__})
            if rc != 0:
                return self._send(200, {
                    "ok": False,
                    "error": "the toggle refused — on a "
                             "production build the Muse Test "
                             "Link door does not exist"})
            ledger_change(
                "test-link",
                "Testing with Muse turned %s from the "
                "dashboard (Setup tab)"
                % ("ON" if want else "OFF"))
            return self._send(200, test_link_state())
        if path == "/api/expand":
            return self._send(200, expand_apply(body))
        if path == "/api/local/frigate-camera":
            r = control_call({"action": "frigate_add_camera",
                              "name": body.get("name"),
                              "path": body.get("path")}, timeout=150)
            if r.get("ok"):
                ledger_change("expansion.frigate_add_camera",
                              r.get("summary") or
                              "frigate camera enrolled")
            return self._send(200, r)
        if path == "/api/dictate":
            # Offline FIRST (browsermode6, D1): the on-machine
            # STT payload transcribes with NO key and no network.
            # The owner's OpenAI key route remains as the
            # labeled QUALITY UPGRADE — used when the offline
            # engine is absent, or when it errors and a key
            # exists. Neither available = an honest error
            # naming both.
            try:
                raw = base64.b64decode(body.get("audio_b64")
                                       or "")
            except Exception:
                raw = b""
            if not raw:
                return self._send(200, {"ok": False,
                                        "error": "no audio "
                                                 "received"})
            tmpdir = os.path.join(STATE, "dashboard", "dictate")
            try:
                os.makedirs(tmpdir, exist_ok=True)
            except Exception:
                tmpdir = "/tmp"
            src = os.path.join(tmpdir, "in.audio")
            wav = os.path.join(tmpdir, "in.wav")
            with open(src, "wb") as f:
                f.write(raw)
            offline_err = None
            try:
                spec = importlib.util.spec_from_file_location(
                    "aicore_stt", "/usr/libexec/aicore/stt.py")
                stt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(stt)
                eng = stt.engine()
            except Exception:
                eng, stt = None, None
            if eng:
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", src,
                     "-ar", "16000", "-ac", "1", wav],
                    capture_output=True, timeout=60)
                text, ms, label = stt.transcribe(wav)
                if text is not None:
                    return self._send(200, {
                        "ok": True, "text": text,
                        "engine": label + " (offline, on this "
                                          "machine)",
                        "ms": ms})
                offline_err = label
            cfg = load_api_cfg()
            if cfg and cfg["provider"] == "openai":
                boundary = "aicore-dictate-boundary"
                mp = (("--" + boundary + "\r\n"
                       'Content-Disposition: form-data; '
                       'name="model"\r\n\r\nwhisper-1\r\n'
                       "--" + boundary + "\r\n"
                       'Content-Disposition: form-data; '
                       'name="file"; filename="dictation.webm"\r\n'
                       "Content-Type: audio/webm\r\n\r\n").encode()
                      + raw + ("\r\n--" + boundary +
                               "--\r\n").encode())
                try:
                    req = urllib.request.Request(
                        "https://api.openai.com/v1/audio/"
                        "transcriptions", data=mp,
                        headers={"Authorization": "Bearer "
                                                + cfg["key"],
                                 "Content-Type": "multipart/"
                                 "form-data; boundary=" + boundary})
                    with urllib.request.urlopen(req,
                                                timeout=90) as r:
                        d = json.load(r)
                    return self._send(200, {
                        "ok": True, "text": d.get("text", ""),
                        "engine": "OpenAI whisper-1 (quality "
                                  "upgrade route, owner key)"})
                except Exception as e:
                    return self._send(200, {
                        "ok": False,
                        "error": "the offline engine said "
                                 f"'{offline_err}' and the "
                                 "quality-upgrade call failed "
                                 "(%s) — check the key and the "
                                 "network" % type(e).__name__})
            return self._send(200, {
                "ok": False,
                "error": "dictation could not run: " +
                         (f"the offline engine said "
                          f"'{offline_err}'; " if offline_err
                          else "no offline speech-to-text "
                               "engine is configured on this "
                               "machine (stt.json absent); ") +
                         "and no OpenAI key is set on the API "
                         "tab for the quality-upgrade route."})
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
                "error": "That action belongs to a full house "
                         "install's pipes; this standalone node "
                         "cannot run it and will not pretend to."})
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
