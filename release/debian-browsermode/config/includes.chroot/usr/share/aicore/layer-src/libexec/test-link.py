#!/usr/bin/env python3
"""test-link.py — the Muse Test Link (the owner's ruling,
2026-12-11; GLOSSARY term "Muse Test Link").

PLAIN: a testing-only door in a bare-metal test build. Once
this machine is authenticated on the owner's tailnet, it
announces itself ready on the tailnet ONLY, and Muse's
first attempt to reach it pops an approval card in the
owner's Muse app — after approval, Muse has a direct
SSH/dashboard path for that test session. Nothing is
exposed on the LAN or the public internet.

PRECISE shape:
  * The door exists only on TEST builds. The build stamps
    /etc/aicore/build-flavor.conf (BUILD_FLAVOR=test |
    production). On a production build the greeter offers
    no toggle, `on` refuses, and serve() exits inert even
    if the unit is enabled — the door is absent by
    construction, not merely switched off.
  * On a test build the greeter/installer toggle
    "Testing with Muse" defaults ON. The owner can turn
    it off at install or any time after (aicore-test-link
    off); the record is /var/lib/aicore/test-link.json and
    an owner's record is never clobbered by ensure.
  * serve() waits for network + Tailscale BackendState
    Running, then: verifies the key-only sshd drop-in is
    in place (writes it if missing — it never weakens
    it), enables + starts the base's sshd unit, asks
    tailscale for SSH (tailscale set --ssh, best-effort,
    outcome recorded), and serves the ready endpoint
    bound to the machine's tailnet IPv4 ONLY.
  * The endpoint answers GET / (or /ready) with JSON:
    {service, build_id, machine_id, dashboard, flavor,
    ts}. There is no code path that binds any other
    address — the bind target is the exact tailnet IP
    string tailscale reports, verified inside
    100.64.0.0/10 before the bind.
  * NO default password exists on this door or anywhere
    in this layer: SSH here is key-only (the install-set
    owner password ruling, 2026-12-11, stands).

Commands:
  ensure   greeter/installer stage: create the state
           record from the build flavor if none exists
  on|off   the owner's toggle (refused on production)
  status   print flavor, record, tailscale + endpoint
           state
  serve    the aicore-testlink.service body

State: /var/lib/aicore/test-link.json (the AICORE_STATE
env var overrides the state dir, for tests). Flavor:
/etc/aicore/build-flavor.conf (AICORE_FLAVOR_CONF
overrides the path, for tests). Stdlib only.
"""
import http.server
import json
import os
import subprocess
import sys
import time
import urllib.request

STATE = os.environ.get("AICORE_STATE", "/var/lib/aicore")
RECORD = os.path.join(STATE, "test-link.json")
LEDGER = os.path.join(STATE, "changes.jsonl")
FLAVOR_CONF = os.environ.get("AICORE_FLAVOR_CONF",
                             "/etc/aicore/build-flavor.conf")
DROPIN = "/etc/ssh/sshd_config.d/60-aicore.conf"
DROPIN_BODY = ("# AI Core SSH posture: key-only.\n"
               "PasswordAuthentication no\n"
               "KbdInteractiveAuthentication no\n"
               "PubkeyAuthentication yes\n"
               "PermitRootLogin prohibit-password\n")
DEFAULT_PORT = 8911


def flavor():
    """The build stamp: flavor, build id, port, sshd unit."""
    f = {"flavor": "production", "build_id": "unstamped",
         "port": DEFAULT_PORT, "sshd_unit": ""}
    try:
        for ln in open(FLAVOR_CONF):
            ln = ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            k, v = k.strip(), v.strip()
            if k == "BUILD_FLAVOR" and v in ("test", "production"):
                f["flavor"] = v
            elif k == "BUILD_ID" and v:
                f["build_id"] = v
            elif k == "TESTLINK_PORT" and v.isdigit():
                f["port"] = int(v)
            elif k == "SSHD_UNIT" and v:
                f["sshd_unit"] = v
    except Exception:
        pass
    return f


def load():
    try:
        with open(RECORD) as fh:
            d = json.load(fh)
        if isinstance(d, dict) and "mode" in d:
            return d
    except Exception:
        pass
    return None


def save(rec):
    os.makedirs(STATE, exist_ok=True)
    rec["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    tmp = RECORD + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(rec, fh, indent=1)
    os.replace(tmp, RECORD)


def ledger(what):
    try:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        with open(LEDGER, "a") as fh:
            fh.write(json.dumps(
                {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                 "test-link": what}) + "\n")
    except Exception:
        pass


def fresh_record(fl, source):
    if fl["flavor"] == "production":
        return {"mode": "absent", "enabled": False,
                "flavor": "production", "source": source,
                "reason": "production build — the Muse Test "
                          "Link is a test-build door and does "
                          "not exist here"}
    return {"mode": "testing-with-Muse", "enabled": True,
            "flavor": "test", "source": source,
            "toggle": "Testing with Muse",
            "serve_state": "not-started"}


def cmd_ensure(source="greeter"):
    fl = flavor()
    rec = load()
    if rec is not None:
        print(f"test-link: record exists (mode={rec.get('mode')}, "
              f"enabled={rec.get('enabled')}, "
              f"source={rec.get('source')}) — kept")
        return 0
    rec = fresh_record(fl, source)
    save(rec)
    ledger(f"ensure: mode={rec['mode']} enabled={rec['enabled']} "
           f"(source={source})")
    print(f"test-link: {rec['mode']} "
          f"(flavor={fl['flavor']}, enabled={rec['enabled']})")
    return 0


def cmd_toggle(on):
    fl = flavor()
    if fl["flavor"] == "production":
        print("test-link: this is a production build — the "
              "Muse Test Link door does not exist here and "
              "cannot be switched on")
        return 1
    rec = load() or fresh_record(fl, "greeter")
    rec["enabled"] = bool(on)
    rec["source"] = "owner"
    rec["mode"] = "testing-with-Muse"
    save(rec)
    ledger(f"toggle {'on' if on else 'off'} (owner)")
    print(f"test-link: Testing with Muse "
          f"{'ON' if on else 'OFF'} (owner)")
    return 0


def run(cmd, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout,
                           stdin=subprocess.DEVNULL)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return -1, f"{type(e).__name__}: {e}"


def tailscale_state():
    """(BackendState, tailnet IPv4) from tailscale's own JSON."""
    rc, out = run(["tailscale", "status", "--json"], timeout=15)
    if rc != 0:
        return "unavailable", ""
    try:
        d = json.loads(out)
    except Exception:
        return "unparsable", ""
    ip = ""
    for cand in ((d.get("Self") or {}).get("TailscaleIPs") or []):
        parts = str(cand).split(".")
        if len(parts) == 4 and parts[0] == "100":
            try:
                second = int(parts[1])
            except Exception:
                continue
            if 64 <= second <= 127:  # 100.64.0.0/10 only
                ip = str(cand)
                break
    return d.get("BackendState", "unknown"), ip


def sshd_unit(fl):
    if fl.get("sshd_unit"):
        return fl["sshd_unit"]
    for unit in ("sshd.service", "ssh.service"):
        rc, _ = run(["systemctl", "cat", unit], timeout=10)
        if rc == 0:
            return unit
    return ""


def dashboard_health():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8099/",
                                    timeout=3) as r:
            return "ok" if r.status == 200 else f"http-{r.status}"
    except Exception as e:
        return f"unreachable ({type(e).__name__})"


def machine_id():
    for p in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            v = open(p).read().strip()
            if v:
                return v
        except Exception:
            pass
    return "unknown"


class ReadyHandler(http.server.BaseHTTPRequestHandler):
    fl = {}
    ip = ""

    def do_GET(self):
        if self.path not in ("/", "/ready"):
            self.send_response(404)
            self.end_headers()
            return
        body = json.dumps({
            "service": "muse-test-link",
            "ready": True,
            "build_id": self.fl.get("build_id", "unstamped"),
            "machine_id": machine_id(),
            "dashboard": dashboard_health(),
            "flavor": self.fl.get("flavor", "test"),
            "tailnet_ip": self.ip,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def serve():
    fl = flavor()
    rec = load() or fresh_record(fl, "service")
    if fl["flavor"] == "production":
        rec["serve_state"] = "inert (production build)"
        save(rec)
        print("test-link serve: production build — door "
              "absent, exiting inert")
        return 0
    if not rec.get("enabled"):
        rec["serve_state"] = "off (owner toggle)"
        save(rec)
        print("test-link serve: Testing with Muse is OFF "
              "(owner toggle) — exiting")
        return 0
    rec["mode"] = "testing-with-Muse"
    rec["serve_state"] = "waiting-for-tailscale-auth"
    save(rec)
    print("test-link serve: waiting for network + Tailscale "
          "BackendState Running")
    # --- wait for tailnet auth --------------------------------
    ip = ""
    last_note = 0.0
    while True:
        state, ip = tailscale_state()
        if state == "Running" and ip:
            break
        if time.time() - last_note > 300:
            last_note = time.time()
            r = load() or rec
            r["serve_state"] = "waiting-for-tailscale-auth"
            r["tailscale_backend"] = state
            save(r)
        time.sleep(15)
    # --- the door-open steps, each recorded -------------------
    steps = {}
    try:
        cur = ""
        try:
            cur = open(DROPIN).read()
        except Exception:
            pass
        if "PasswordAuthentication no" in cur:
            steps["sshd_dropin"] = "present (key-only)"
        else:
            os.makedirs(os.path.dirname(DROPIN), exist_ok=True)
            with open(DROPIN, "w") as fh:
                fh.write(DROPIN_BODY)
            steps["sshd_dropin"] = "written (key-only)"
    except Exception as e:
        steps["sshd_dropin"] = f"FAILED: {e}"
    unit = sshd_unit(fl)
    if unit:
        rc, _ = run(["systemctl", "enable", "--now", unit],
                    timeout=60)
        steps["sshd_unit"] = f"{unit} enable --now rc={rc}"
    else:
        steps["sshd_unit"] = "no sshd unit found"
    rc, out = run(["tailscale", "set", "--ssh"], timeout=30)
    steps["tailscale_ssh"] = (f"set --ssh rc={rc}"
                              if rc == 0 else
                              f"set --ssh rc={rc} (recorded; the "
                              f"owner's tailscale up --ssh also "
                              f"covers this)")
    rec = load() or rec
    rec.update({"serve_state": "ready", "tailnet_ip": ip,
                "port": fl["port"], "steps": steps,
                "build_id": fl["build_id"]})
    save(rec)
    ledger(f"ready on tailnet {ip}:{fl['port']} "
           f"steps={steps}")
    print(f"test-link serve: READY on {ip}:{fl['port']} "
          f"(tailnet only)")
    # --- serve the ready endpoint, tailnet bind ONLY ---------
    ReadyHandler.fl = fl
    ReadyHandler.ip = ip
    httpd = http.server.HTTPServer((ip, fl["port"]),
                                   ReadyHandler)
    try:
        while True:
            httpd.handle_request()
            state, ip2 = tailscale_state()
            if state == "Running" and ip2 and ip2 != ip:
                # tailnet address changed: rebind to the
                # new exact address, never a wildcard.
                httpd.server_close()
                ip = ip2
                ReadyHandler.ip = ip
                httpd = http.server.HTTPServer(
                    (ip, fl["port"]), ReadyHandler)
                r = load() or rec
                r["tailnet_ip"] = ip
                save(r)
                print(f"test-link serve: rebound to {ip}")
    except KeyboardInterrupt:
        pass
    return 0


def cmd_status():
    fl = flavor()
    rec = load()
    state, ip = tailscale_state()
    print(f"flavor: {fl['flavor']} (build {fl['build_id']}, "
          f"port {fl['port']})")
    print(f"record: {json.dumps(rec) if rec else 'absent'}")
    print(f"tailscale: BackendState={state} "
          f"tailnet_ip={ip or 'none'}")
    return 0


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "ensure":
        return cmd_ensure(sys.argv[2] if len(sys.argv) > 2
                          else "greeter")
    if cmd == "on":
        return cmd_toggle(True)
    if cmd == "off":
        return cmd_toggle(False)
    if cmd == "serve":
        return serve()
    if cmd == "status":
        return cmd_status()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
