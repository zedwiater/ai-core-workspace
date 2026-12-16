#!/usr/bin/env python3
"""A mock model tier for grading the router. A REAL process: it serves
/health and /infer over HTTP, writes a heartbeat file every 100ms (so a
SIGSTOP pause is observable as a frozen heartbeat), and logs every
catchable signal it receives (so the suite can prove the router never
interrupts a job — SIGTERM/SIGINT/SIGHUP receipts, or their absence).

Degradation is injected through a control file: {latency_ms, error_rate,
fail} — the health loop's predictive leg is graded against it.
Usage: mock_tier.py <name> <port> <workdir> [boot_delay_sec]
"""
import json, os, signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

name, port, workdir = sys.argv[1], int(sys.argv[2]), sys.argv[3]
boot_delay = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
os.makedirs(workdir, exist_ok=True)
siglog = os.path.join(workdir, "signals.log")
hb = os.path.join(workdir, "heartbeat")
ctl_path = os.path.join(workdir, "control.json")

def log_signal(sig, frame):
    with open(siglog, "a") as f:
        f.write(f"{time.time():.3f} signal {sig}\n")
    if sig in (signal.SIGTERM, signal.SIGINT):
        # behave like a well-mannered seat: finish fast and exit
        threading.Thread(target=lambda: (time.sleep(0.2), os._exit(0)), daemon=True).start()

for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGUSR1):
    signal.signal(s, log_signal)

def control():
    try: return json.load(open(ctl_path))
    except Exception: return {}

def heartbeat():
    n = 0
    while True:
        n += 1
        try:
            with open(hb, "w") as f: f.write(str(n))
        except OSError: pass
        time.sleep(0.1)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/health":
            c = control()
            # degradation can be pinned to one pid, so a fresh-cycled
            # instance (new pid) reads healthy — process-local rot does
            # not follow the component across a fresh flake cycle.
            if "only_pid" in c and c["only_pid"] != os.getpid():
                c = {}
            if c.get("fail"):
                self.send_response(500); self.end_headers(); return
            self._send({"ok": True, "tier": name,
                        "latency_ms": c.get("latency_ms", 5),
                        "error_rate": c.get("error_rate", 0.0)})
        else:
            self.send_response(404); self.end_headers()
    def do_POST(self):
        if self.path == "/infer":
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
            dur = float(body.get("dur", 1.0))
            t0 = time.time()
            time.sleep(dur)
            self._send({"tier": name, "slept": dur, "took": round(time.time() - t0, 2)})
        else:
            self.send_response(404); self.end_headers()

if boot_delay: time.sleep(boot_delay)
threading.Thread(target=heartbeat, daemon=True).start()
with open(os.path.join(workdir, "ready"), "w") as f: f.write(str(os.getpid()))
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
