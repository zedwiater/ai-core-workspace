#!/usr/bin/env python3
"""aicore dashboard serve — stdlib-only. GET / HTML frame, GET /api/state JSON state read.
Port: AICORE_DASHBOARD_PORT env or 8099. Bind: AICORE_DASHBOARD_BIND env or 127.0.0.1 (loopback default; set 0.0.0.0 only to serve beyond this machine on purpose)."""
import json, os, socket, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
PORT = int(os.environ.get("AICORE_DASHBOARD_PORT", "8099"))
BIND = os.environ.get("AICORE_DASHBOARD_BIND", "127.0.0.1")
EXPECT = "/var/lib/aicore/expectations.md"
def state():
    try:
        exp = open(EXPECT).read()[:4000]
    except OSError:
        exp = "(expectation table not generated yet; run aicore-greeter)"
    return {"service":"aicore-dashboard","track":"debian","hostname":socket.gethostname(),
            "ts":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"expectations_md":exp}
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        if self.path=="/api/state":
            body=json.dumps(state(),indent=1).encode()
            self.send_response(200); self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
        s=state()
        html=("<!doctype html><title>AI Core — Debian track</title><h1>AI Core dashboard (Debian track)</h1>"
              f"<p>host: {s['hostname']} · {s['ts']}</p>"
              "<p>Dashboard-as-desktop frame on a conventional shell on this track; Hyprland/Quickshell parity is NOT claimed (see expectation table).</p><pre>"
              + s["expectations_md"].replace("<","&lt;") + "</pre>").encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(html))); self.end_headers(); self.wfile.write(html)
if __name__=="__main__":
    ThreadingHTTPServer((BIND,PORT),H).serve_forever()
