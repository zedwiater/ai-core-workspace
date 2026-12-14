#!/usr/bin/env python3
"""aicore floor — deterministic script floor (Layer 2, never-zero).
Stdlib only. Answers predictable daily asks without any model:
  time | date | hostname | disk | uptime
Usage: floor.py ask <name>   -> one JSON line, receipt-shaped.
       floor.py battery      -> 3 timed asks, ms per ask (PROPOSED <=1000 ms, spec SS3.2).
"""
import glob, json, os, shutil, socket, subprocess, sys, time
import urllib.request

STATE = "/var/lib/aicore"

# The fixed action set a registered voice/quick command may run
# (browsermode6, T-D6d). Registration happens through the
# dashboard's Expansion surface; the floor only ever executes
# actions from THIS list — a phrase can never smuggle a shell.
COMMAND_ACTIONS = ("camera_snapshot", "transcribe_queue",
                   "seat_status", "time", "disk", "uptime")


def _frigate_snapshot(capdir, path):
    """Frigate is the camera tier: when it is live on loopback
    it already holds the node's cameras (its capture ffmpeg
    owns /dev/video0 — a direct fswebcam grab then fails
    'device busy', found in the 2026-12-12 rig grade), and
    its latest.jpg IS the current frame. Returns (ok, note)
    or None when Frigate is not the camera's owner here."""
    try:
        with urllib.request.urlopen(
                "http://127.0.0.1:5000/api/config",
                timeout=5) as r:
            cfg = json.load(r)
        cams = sorted((cfg.get("cameras") or {}).keys())
        if not cams:
            return None
        cam = cams[0]
        with urllib.request.urlopen(
                "http://127.0.0.1:5000/api/%s/latest.jpg" % cam,
                timeout=10) as r:
            data = r.read()
        if len(data) < 1000:
            return None
        with open(path, "wb") as f:
            f.write(data)
        return True, (f"camera snapshot saved (via Frigate "
                      f"camera '{cam}'): {path}")
    except Exception:
        return None


def _cmd_camera_snapshot():
    devs = sorted(glob.glob("/dev/video*"))
    if devs:
        capdir = os.path.join(STATE, "captures")
        os.makedirs(capdir, exist_ok=True)
        path = os.path.join(
            capdir, "snap-" + time.strftime("%Y%m%d-%H%M%S") + ".jpg")
        got = _frigate_snapshot(capdir, path)
        if got:
            return got
        r = subprocess.run(["fswebcam", "-d", devs[0], "-r",
                            "1280x720", "--no-banner", path],
                           capture_output=True, text=True, timeout=30)
        if r.returncode == 0 and os.path.exists(path):
            return True, f"camera snapshot saved: {path}"
        return False, "fswebcam failed: " + \
            (r.stderr or "").strip()[:160]
    try:
        with open(os.path.join(STATE, "expansions.json")) as f:
            exp = json.load(f)
    except Exception:
        exp = {}
    for p in exp.get("av_paths", []) or []:
        if p.get("kind") == "video" and \
                p.get("source_type") == "stream" and p.get("ref"):
            capdir = os.path.join(STATE, "captures")
            os.makedirs(capdir, exist_ok=True)
            path = os.path.join(
                capdir, "snap-" + time.strftime("%Y%m%d-%H%M%S")
                + ".jpg")
            r = subprocess.run(
                ["ffmpeg", "-nostdin", "-loglevel", "error",
                 "-i", p["ref"], "-frames:v", "1", "-y", path],
                capture_output=True, text=True, timeout=30)
            if r.returncode == 0 and os.path.exists(path):
                return True, f"camera snapshot saved from stream " \
                             f"{p['ref']}: {path}"
            return False, "stream grab failed: " + \
                (r.stderr or "").strip()[:160]
    return False, "no camera device on this machine (no " \
                  "/dev/video*) and no stream source configured " \
                  "— nothing to capture, stated not faked"


def _cmd_transcribe_queue():
    r = subprocess.run(["/usr/bin/python3",
                        "/usr/libexec/aicore/transcribe-worker.py",
                        "--once"],
                       capture_output=True, text=True, timeout=900)
    line = (r.stdout or "").strip().splitlines()
    return r.returncode == 0, (line[0] if line else "worker ran")


def _cmd_seat_status():
    bits = []
    for port, name in ((11435, "always-seat"),
                       (11436, ".cpp seat")):
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/health",
                    timeout=2) as r:
                bits.append(f"{name} :{port} health {r.status}")
        except Exception as e:
            bits.append(f"{name} :{port} not answering "
                        f"({type(e).__name__})")
    return True, "; ".join(bits)


def run_command_action(action):
    if action == "camera_snapshot":
        return _cmd_camera_snapshot()
    if action == "transcribe_queue":
        return _cmd_transcribe_queue()
    if action == "seat_status":
        return _cmd_seat_status()
    out = ask(action)
    return (out is not None), (out or "floor could not run it")


def registered_commands():
    try:
        with open(os.path.join(STATE, "expansions.json")) as f:
            exp = json.load(f)
    except Exception:
        return {}
    out = {}
    for c in exp.get("commands", []) or []:
        phrase = (c.get("phrase") or "").strip().lower()
        if phrase and c.get("action") in COMMAND_ACTIONS:
            out[phrase] = c["action"]
    return out


def command_delta(phrase, action, ok, result):
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "kind": "voice-command", "source": "aicore-floor",
           "phrase": phrase, "action": action, "ok": bool(ok),
           "note": result}
    try:
        d = os.path.join(STATE, "deltas")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "commands.jsonl")
        with open(p, "a") as f:
            f.write(json.dumps(rec) + "\n")
        try:
            os.chmod(p, 0o664)
        except Exception:
            pass
    except Exception:
        pass
    return rec


_ARITH_WORDS = {"plus": "+", "minus": "-", "times": "*",
                "multiplied by": "*", "divided by": "/",
                "over": "/"}


def _arith(name):
    """Deterministic arithmetic — the trivial-ask floor leg
    (final-revision gate 8, metal 2026-12-14: "17 plus 25"
    took the seat 14.0s; a script floor that cannot do sums
    is not a floor). Accepts "17 plus 25", "17 + 25",
    "what is 17 plus 25", "12 * 3 - 4". Evaluates a FLAT
    chain of numbers and + - * / only, left to right with
    * / binding tighter — parsed token by token here, never
    eval(). Returns the answer string or None."""
    s = " " + name.strip().lower().strip("?.! ") + " "
    for pre in (" what is ", " what s ", " calculate ",
                " compute ", " solve "):
        if s.startswith(pre):
            s = " " + s[len(pre):]
            break
    s = s.strip()
    for w, sym in sorted(_ARITH_WORDS.items(),
                         key=lambda kv: -len(kv[0])):
        s = s.replace(" %s " % w, " %s " % sym)
    toks = s.split()
    if len(toks) < 3 or len(toks) % 2 == 0:
        return None
    nums, ops = [], []
    for i, t in enumerate(toks):
        if i % 2 == 0:
            try:
                nums.append(float(t.replace(",", "")))
            except ValueError:
                return None
        else:
            if t not in "+-*/x":
                return None
            ops.append("*" if t == "x" else t)
    # * and / first, then + and -, strictly left to right.
    vals = [nums[0]]
    low = []
    for op, n in zip(ops, nums[1:]):
        if op == "*":
            vals[-1] = vals[-1] * n
        elif op == "/":
            if n == 0:
                return "division by zero — undefined"
            vals[-1] = vals[-1] / n
        else:
            low.append(op)
            vals.append(n)
    out = vals[0]
    for op, n in zip(low, vals[1:]):
        out = out + n if op == "+" else out - n
    if out == int(out) and abs(out) < 1e15:
        out = int(out)
    else:
        out = round(out, 6)
    return "%s = %s" % (name.strip(), out)


def ask(name):
    _a = _arith(name)
    if _a is not None:
        return _a
    if name == "time":
        return time.strftime("%Y-%m-%d %H:%M:%S %Z")
    if name == "date":
        return time.strftime("%A %Y-%m-%d")
    if name == "hostname":
        return socket.gethostname()
    if name == "disk":
        u = shutil.disk_usage("/")
        return f"/ {u.used//2**30}Gi used / {u.total//2**30}Gi total, {u.free//2**30}Gi free"
    if name == "uptime":
        with open("/proc/uptime") as f:
            s = float(f.read().split()[0])
        return f"up {int(s//3600)}h{int(s%3600//60)}m"
    if name in ("reboot", "update window", "update-window"):
        # D-3 (2026-12-11): the chat channel for the reboot
        # announcer — anyone asking the floor about reboots
        # gets the recorded window and, when one is pending,
        # the announced reboot, from the same state files the
        # dashboard shows. Never invented: absent records say
        # so.
        def _load(fn):
            try:
                with open(os.path.join(STATE, fn)) as f:
                    return json.load(f)
            except Exception:
                return {}
        win = _load("update-window.json").get("window")
        ann = _load("reboot-announce.json")
        ks = _load("kernel-update-state.json")
        if ann.get("state") == "announced":
            return (f"a reboot is scheduled: kernel "
                    f"{ann.get('pending_kernel')} at "
                    f"{ann.get('reboot_at')} (your update "
                    f"window, {win or '?'}; announced "
                    f"{ann.get('announced_ts')})")
        if ks.get("pending_kernel"):
            return (f"kernel {ks['pending_kernel']} is "
                    f"installed and waiting; it takes effect "
                    f"at the next reboot, which is scheduled "
                    f"only at your update window "
                    f"({win or 'not recorded yet'}) and will "
                    f"be announced 2 hours ahead")
        return (f"no reboot is scheduled. Kernel updates "
                f"install in the background and reboot only "
                f"at your update window "
                f"({win or 'not recorded yet'}), announced "
                f"2 hours ahead")
    return None

def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "ask":
        name = " ".join(sys.argv[2:])
        t0 = time.perf_counter()
        out = ask(name)
        if out is None:
            cmds = registered_commands()
            action = cmds.get(name.strip().lower())
            if action:
                ok, result = run_command_action(action)
                ms = (time.perf_counter() - t0) * 1000
                command_delta(name, action, ok, result)
                print(json.dumps({"ask": name, "ok": bool(ok),
                                  "command": action,
                                  "answer": result,
                                  "ms": round(ms, 2),
                                  "ledgered": "deltas/commands.jsonl"}))
                return 0
        ms = (time.perf_counter() - t0) * 1000
        if out is None:
            print(json.dumps({"ask": name, "ok": False,
                              "soft_fail": "not in the floor map; honest defer, no invention"}))
            return 0
        print(json.dumps({"ask": name, "ok": True, "answer": out, "ms": round(ms, 2)}))
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "battery":
        rows = []
        for name in ("time", "disk", "hostname"):
            t0 = time.perf_counter()
            out = ask(name)
            ms = (time.perf_counter() - t0) * 1000
            rows.append({"ask": name, "ok": out is not None, "answer": out,
                         "ms": round(ms, 3), "proposed_limit_ms": 1000,
                         "within_proposed": ms <= 1000})
        print(json.dumps({"battery": rows,
                          "note": "limit is PROPOSED (spec SS3.2), the owner red pen pending"}, indent=1))
        return 0
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
