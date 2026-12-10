#!/usr/bin/env python3
"""aicore dashboard — the REAL dashboard UI, base-agnostic (browsermode4).

PLAIN: browsermode3 shipped a 31-line expectation-table page at
:8099 and called it the dashboard. Zak's verdict: not the real UI.
This server serves the actual AI Core dashboard — the same
index.html + app.js the house PC runs (ported into the layer,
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
  pipes) — that machinery lives on the house PC; the endpoints
  answer with the reason on their face instead of pretending.
Port: AICORE_DASHBOARD_PORT or 8099. Bind: AICORE_DASHBOARD_BIND
or 127.0.0.1 (loopback default). Stdlib only.
"""
import importlib.util, json, os, socket, subprocess, sys, time
import urllib.request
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
                    {"what": "This machine's own units",
                     "why": "The aicore-* units and tailscaled run "
                            "under systemd on this box; their live "
                            "state is on the Overview tab. Starting/"
                            "stopping them is a terminal job "
                            "(systemctl), not a web button — the "
                            "dashboard observes them."}]})
        if path == "/api/personalize":
            return self._send(200, {"ok": True, "knobs": {},
                                    "note": "No personalizer on this "
                                            "standalone node yet."})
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
            ans, ms, via = seat_ask(q)
            if ans is None:
                return self._send(200, {
                    "ok": False,
                    "answer": "The seat is not answering right now "
                              "(aicore-seat.service). The floor "
                              "still answers: aicore-floor status "
                              "in a terminal.",
                    "tier_label": "seat (this machine) — down",
                    "seconds": round(ms / 1000, 1),
                    "notes": ["seat via " + via + " failed; honest "
                              "soft-fail, nothing fabricated"]})
            return self._send(200, {
                "ok": True, "answer": ans,
                "tier_label": "seat (this machine's bundled small "
                              "model)",
                "seconds": round(ms / 1000, 1), "ms": ms, "via": via,
                "notes": ["answered from weights on this machine "
                          "(loopback only)"]})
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
            return self._send(200, {
                "ok": True,
                "web": {"ok": True, "results": hits,
                        "note": "web lane is off on this standalone "
                                "node; these are this machine's "
                                "crawl-index hits"},
                "note": "one-bar over this machine's crawl index"})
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
