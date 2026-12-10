#!/usr/bin/env python3
"""aicore dashboard serve — stdlib-only. GET / HTML frame, GET /api/state
JSON state read, GET /api/control control-backend state read.
Port: AICORE_DASHBOARD_PORT env or 8099. Bind: AICORE_DASHBOARD_BIND env
or 127.0.0.1 (loopback default; set 0.0.0.0 only to serve beyond this
machine on purpose).

CONTROL BACKEND — the base-agnostic closure (Arch full-package build,
2026-12-09): the reference home install's dashboard control backend
imports a house-only module (the lights/HA module, which owns that
specific home's assistant token).
That coupling is why the Dec-3 Arch guest proof could not run the full
backend on a strange system. This build closes the gap by NOT carrying
any house backend: /api/control answers a structured stub — control
pipes are per-install add-ons bound to a specific home system, and on
a no-house install the honest state is "not installed", read from this
endpoint like any other state read (spec SS2 four-part test: the stub
IS the state read; there is no backend pipe and no surface claim
beyond it). No file in this image imports, embeds, or references the
house system."""
import json, os, socket, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
PORT = int(os.environ.get("AICORE_DASHBOARD_PORT", "8099"))
BIND = os.environ.get("AICORE_DASHBOARD_BIND", "127.0.0.1")
EXPECT = "/var/lib/aicore/expectations.md"

CONTROL = {
    "backend": "none-on-this-base",
    "status": "not-installed",
    "detail": ("Control pipes (lights, home-assistant, house seats) are "
               "per-install add-ons bound to one specific home system. "
               "This base-agnostic build ships none; a home install adds "
               "its own backend behind this endpoint. Nothing here "
               "imports or references any particular house."),
    "endpoints": [],
}

def state():
    try:
        exp = open(EXPECT).read()[:4000]
    except OSError:
        exp = "(expectation table not generated yet; run aicore-greeter)"
    return {"service": "aicore-dashboard", "track": "arch",
            "hostname": socket.gethostname(),
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "control": CONTROL,
            "expectations_md": exp}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, obj):
        body = json.dumps(obj, indent=1).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/api/state":
            self._json(state()); return
        if self.path == "/api/control":
            self._json(CONTROL); return
        s = state()
        html = ("<!doctype html><title>AI Core — Arch track</title>"
                "<h1>AI Core dashboard (Arch track)</h1>"
                f"<p>host: {s['hostname']} · {s['ts']}</p>"
                "<p>Dashboard-as-desktop: this page is the desktop's "
                "center window (Hyprland/Quickshell shell around it). "
                "Control backend: not installed on this base — see "
                "/api/control.</p><pre>"
                + s["expectations_md"].replace("<", "&lt;") + "</pre>").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers(); self.wfile.write(html)

if __name__ == "__main__":
    ThreadingHTTPServer((BIND, PORT), H).serve_forever()
