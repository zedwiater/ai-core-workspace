#!/usr/bin/env python3
"""dashboard_headless.py — AI Core CLI headless dashboard serve.

PLAIN: the CLI distro has no desktop, so its dashboard is a plain
web page served by the Python standard library alone: GET / shows
the tier/expectation table, the floor status, and the index stats;
GET /api/status, /api/census and /api/search?q=... answer as JSON
for scripts and agents. Same backend-first rule as the spec: the
page is a window on the pipes, never the pipe itself.

WHY THIS FILE EXISTS (stated plainly): the repo at 402254b has no
headless dashboard entry — source/app/ai-client.py is the GTK
desktop client and does not serve HTTP. This is the minimal honest
headless serve built for the CLI segment, reading the same state
files the greeter writes.

Env: AI_CORE_CLI_PORT (default 8100), AI_CORE_CLI_PREFIX, AI_CORE_CLI_STATE.
"""
import html, json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PREFIX = os.environ.get("AI_CORE_CLI_PREFIX", "/opt/ai-core-cli")
STATE = os.environ.get("AI_CORE_CLI_STATE", os.path.join(PREFIX, "state"))
PORT = int(os.environ.get("AI_CORE_CLI_PORT", "8100"))
sys.path.insert(0, os.path.join(PREFIX, "cli"))

def load(name):
    try:
        return json.load(open(os.path.join(STATE, name)))
    except Exception:
        return None

def status():
    g = load("greeter.json") or {}
    e = load("expectations.json") or {}
    idx = os.path.join(STATE, "index.json")
    chunks = None
    if os.path.exists(idx):
        import cli_index
        chunks = json.load(open(idx))["chunks"]
    return {"service": "ai-core-cli-dashboard", "host": os.uname().nodename,
            "tier_formed": g.get("tier_formed", "unknown"),
            "index_chunks": chunks, "index_kind": "lexical-tfidf",
            "tiers": [{"tier": t["tier"], "status": t["status"]}
                      for t in e.get("expectations", {}).get("tiers", [])]}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def _send(self, code, body, ctype):
        b = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/status":
            self._send(200, json.dumps(status(), indent=1), "application/json")
        elif u.path == "/api/census":
            e = load("expectations.json")
            self._send(200 if e else 404, json.dumps(e or {"error": "no census"}, indent=1), "application/json")
        elif u.path == "/api/search":
            import cli_index
            q = parse_qs(u.query).get("q", [""])[0]
            self._send(200, json.dumps(cli_index.search(os.path.join(STATE, "index.json"), q, 5), indent=1), "application/json")
        elif u.path == "/":
            s = status()
            rows = "".join(f"<tr><td>{html.escape(t['tier'])}</td><td>{html.escape(t['status'])}</td></tr>" for t in s["tiers"])
            page = (f"<!doctype html><title>AI Core CLI</title>"
                    f"<h1>AI Core CLI — headless dashboard</h1>"
                    f"<p>Host: {html.escape(s['host'])} · Tier formed: {html.escape(str(s['tier_formed']))} · "
                    f"Index: {s['index_chunks']} chunks ({s['index_kind']})</p>"
                    f"<table border=1><tr><th>Tier</th><th>Status</th></tr>{rows}</table>"
                    f"<p>Spec S3 threshold numbers are PROPOSED (Zak's red pen).</p>")
            self._send(200, page, "text/html; charset=utf-8")
        else:
            self._send(404, json.dumps({"error": "not found"}), "application/json")

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
