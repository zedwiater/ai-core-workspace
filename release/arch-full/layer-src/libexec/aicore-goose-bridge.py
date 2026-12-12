#!/usr/bin/env python3
"""aicore-goose-bridge — the AIOS tool bridge for the Goose
harness leg (the swap-in build, 2026-12-12; BUILD-PLAN in
goose-stage/, GLOSSARY term "Goose").

PLAIN: Goose is the conversation leg of this machine's
assistant. It may only touch the machine through THIS bridge:
a short, closed list of typed actions (the manifest below) —
the same actions the deterministic floor and the dashboard
already use. There is no shell tool, no file tool, no general
anything. Reads run at once. Writes are HELD by the mediator
unless the dashboard — the owner's own surface — has
registered a live, one-shot approval for that tool; a held
write is recorded as a proposal, never executed quietly.

SHAPE (three modes, one program):
  stdio   the MCP server Goose launches as its `aicore`
          extension (it runs as the aicore-goose user, a child
          of goose-acp). It holds NO logic and NO privilege:
          it relays JSON-RPC lines between Goose's stdio and
          the mediator's socket.
  serve   the mediator daemon (aicore-goose-bridge.service,
          user aicore). Owns the manifest, the approval store,
          the dispatch onto floor.py / planner state, the
          delta + change ledgers, and the proposal record.
          Sockets: /run/aicore-goose-bridge/goose-bridge.sock
          (0660, group aicore-goose — tool calls; its own dir
          because /run/aicore is group-aicore only and the
          aicore-goose shim could not traverse it — found in
          the first rig grade, 2026-12-12) and /run/aicore/
          goose-admin.sock (0600 — the dashboard's approval +
          status door). The approval token never enters the
          model's context: the dashboard registers an approval
          (tool names + ttl) on the admin socket; a write call
          executes only while a matching unspent approval
          lives, and executing spends it.
  manifest / render-config / version probes for install and
          the battery.

The deterministic floor stays authoritative underneath: read
dispatch calls floor.py's own functions; the write actions
are floor.py's fixed command actions plus the planner write
the dashboard owns. Nothing here re-implements a tier.
Stdlib only.
"""
import glob
import importlib.util
import json
import os
import secrets
import socket
import sys
import threading
import time

STATE = os.environ.get("AICORE_STATE", "/var/lib/aicore")
GOOSE_DIR = os.path.join(STATE, "goose")
RUN_DIR = os.environ.get("AICORE_RUN", "/run/aicore")
BRIDGE_RUN_DIR = os.environ.get("AICORE_BRIDGE_RUN",
                                "/run/aicore-goose-bridge")
BRIDGE_SOCK = os.path.join(BRIDGE_RUN_DIR, "goose-bridge.sock")
ADMIN_SOCK = os.path.join(RUN_DIR, "goose-admin.sock")
PROPOSALS = os.path.join(GOOSE_DIR, "proposals.jsonl")
BRIDGE_LOG = os.path.join(GOOSE_DIR, "bridge-sessions.jsonl")
PLANNER = os.path.join(STATE, "planner.json")
FLOOR_PATH = os.environ.get("AICORE_FLOOR",
                            "/usr/libexec/aicore/floor.py")

# ------------------------------------------------------------------
# The manifest — the ONLY tools Goose ever sees. Derived from
# the floor's action set + the dashboard's planner; never
# hand-duplicated elsewhere (install renders the config's
# available_tools from this list; the battery compares the
# live tools/list against it).
# ------------------------------------------------------------------
READS = {
    "current_time": ("The current local time on this node.",
                     {}),
    "current_date": ("Today's date on this node.", {}),
    "hostname": ("This node's hostname.", {}),
    "disk_usage": ("Disk usage of this node's root filesystem.",
                   {}),
    "uptime": ("How long this node has been up.", {}),
    "seat_status": ("Health of this node's model seats "
                    "(always-seat and .cpp seat).", {}),
    "node_status": ("Composite node status: time, uptime, "
                    "disk, seat health in one read.", {}),
    "loop_state": ("This node's loop configuration state "
                   "(which loops are enabled) from "
                   "loopconfig.json.", {}),
    "list_cameras": ("Camera devices present on this node "
                     "(/dev/video*).", {}),
    "recent_deltas": ("The most recent delta records on this "
                      "node (the learning loop's own log).",
                      {"limit": {"type": "integer",
                                 "minimum": 1, "maximum": 20}}),
}
WRITES = {
    "camera_snapshot": ("Take a camera snapshot on this node "
                        "(saved under the captures dir). "
                        "A write: mediated.", {}),
    "transcribe_queue": ("Run the transcription queue once "
                         "(drains pending mic-watch segments). "
                         "A write: mediated.", {}),
    "planner_add_reminder": (
        "Add a reminder to this node's planner (the "
        "dashboard's Planner tab shows it). A write: mediated.",
        {"text": {"type": "string", "minLength": 1,
                  "maxLength": 200},
         "due": {"type": "string", "maxLength": 40}}),
}
WRITE_NAMES = sorted(WRITES)


def manifest():
    out = []
    for name, (desc, props) in sorted(READS.items()):
        out.append({"name": name, "description": desc,
                    "class": "read",
                    "inputSchema": {"type": "object",
                                    "properties": props}})
    for name, (desc, props) in sorted(WRITES.items()):
        req = [k for k, v in props.items()
               if v.get("minLength")]
        out.append({"name": name, "description": desc,
                    "class": "write",
                    "inputSchema": {"type": "object",
                                    "properties": props,
                                    "required": req}})
    return out


def _floor():
    spec = importlib.util.spec_from_file_location(
        "aicore_floor", FLOOR_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def _append(path, rec):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        try:
            os.chmod(path, 0o664)
        except Exception:
            pass
    except Exception:
        pass


def _delta(kind, note, **kw):
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "kind": kind, "source": "aicore-goose-bridge",
           "note": note}
    rec.update(kw)
    _append(os.path.join(STATE, "deltas", "goose.jsonl"), rec)
    return rec


def _ledger_change(action, summary):
    chg = {"id": "c" + time.strftime("%Y%m%d%H%M%S"),
           "action": action, "target": "this machine",
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "summary": summary, "status": "applied",
           "reverted": False, "before_ref": {}, "after_ref": {},
           "can_revert": False}
    _append(os.path.join(STATE, "changes.jsonl"), chg)
    return chg


# ------------------------------------------------------------------
# Dispatch — the mediator's hands. Reads answer from the
# floor's own functions and the node's state files; writes run
# the floor's fixed command actions / the planner write.
# ------------------------------------------------------------------
def do_read(name, args):
    fl = _floor()
    if name == "current_time":
        return fl.ask("time")
    if name == "current_date":
        return fl.ask("date")
    if name == "hostname":
        return fl.ask("hostname")
    if name == "disk_usage":
        return fl.ask("disk")
    if name == "uptime":
        return fl.ask("uptime")
    if name == "seat_status":
        ok, out = fl.run_command_action("seat_status")
        return out
    if name == "node_status":
        ok, seat = fl.run_command_action("seat_status")
        return ("time %s; %s; %s; seats: %s"
                % (fl.ask("time"), fl.ask("uptime"),
                   fl.ask("disk"), seat))
    if name == "loop_state":
        lc = _load_json(os.path.join(STATE, "loopconfig.json"),
                        {}) or {}
        loops = lc.get("loops") or {}
        if not loops:
            return "no loopconfig recorded on this node yet"
        bits = []
        for k in sorted(loops):
            v = loops[k] or {}
            bits.append("%s=%s" % (
                k, "on" if v.get("enabled") else "off"))
        return "loops: " + ", ".join(bits)
    if name == "list_cameras":
        devs = sorted(glob.glob("/dev/video*"))
        return ("cameras: " + (", ".join(devs) if devs
                               else "none present"))
    if name == "recent_deltas":
        limit = int(args.get("limit") or 5)
        limit = max(1, min(20, limit))
        lines = []
        ddir = os.path.join(STATE, "deltas")
        try:
            files = sorted(glob.glob(os.path.join(ddir, "*.jsonl")),
                           key=os.path.getmtime)
        except Exception:
            files = []
        for p in files:
            try:
                with open(p) as f:
                    for ln in f:
                        ln = ln.strip()
                        if ln:
                            lines.append(ln)
            except Exception:
                pass
        tail = lines[-limit:]
        # Compact one-line-per-record rendering: raw delta JSON
        # (whole ask records, full answers) swamps the small
        # seat model — in the first rig grade it re-read the
        # tool instead of answering (AG3). ts + kind + a short
        # note is what a summary is made from.
        out = []
        for ln in tail:
            try:
                d = json.loads(ln)
                note = str(d.get("note") or d.get("q") or "")[:90]
                out.append("%s %s — %s" % (
                    str(d.get("ts") or "")[11:19],
                    d.get("kind") or "delta", note))
            except Exception:
                out.append(ln[:100])
        return "recent deltas (%d):\n%s" % (
            len(out), "\n".join(out)[:1500])
    return None


def do_write(name, args):
    fl = _floor()
    if name in ("camera_snapshot", "transcribe_queue"):
        ok, out = fl.run_command_action(name)
        return bool(ok), out
    if name == "planner_add_reminder":
        text = (args.get("text") or "").strip()
        if not text:
            return False, "a reminder needs text"
        pl = _load_json(PLANNER, {}) or {"events": [],
                                         "reminders": []}
        pl.setdefault("reminders", []).append({
            "id": str(int(time.time() * 1000)),
            "text": text[:200],
            "due": (args.get("due") or "")[:40],
            "done": False})
        with open(PLANNER, "w") as f:
            json.dump(pl, f, indent=1)
        try:
            os.chmod(PLANNER, 0o664)
        except Exception:
            pass
        return True, "reminder added to the planner: " + text[:200]
    return False, "unknown write action"


# ------------------------------------------------------------------
# Mediator (serve mode)
# ------------------------------------------------------------------
class Mediator:
    def __init__(self):
        self.lock = threading.Lock()
        self.approvals = []  # {token, tools, expires}
        self.calls = 0
        self.held = 0
        self.executed_writes = 0

    # -- approvals -------------------------------------------------
    def approve(self, params):
        tools = [t for t in (params.get("tools") or [])
                 if t in WRITE_NAMES]
        if not tools:
            return {"ok": False,
                    "error": "no mediated write tools named"}
        ttl = int(params.get("ttl_s") or 240)
        ttl = max(10, min(900, ttl))
        token = secrets.token_hex(16)
        with self.lock:
            self.approvals.append({
                "token": token, "tools": tools,
                "expires": time.time() + ttl})
        _delta("goose-approval",
               "dashboard registered a one-shot write approval",
               tools=tools, ttl_s=ttl)
        return {"ok": True, "token": token, "tools": tools,
                "ttl_s": ttl}

    def spend(self, tool):
        now = time.time()
        with self.lock:
            self.approvals = [a for a in self.approvals
                               if a["expires"] > now]
            for i, a in enumerate(self.approvals):
                if tool in a["tools"]:
                    del self.approvals[i]
                    return True
        return False

    # -- tool calls ------------------------------------------------
    def tool_call(self, name, args):
        self.calls += 1
        if name in READS:
            out = do_read(name, args or {})
            _delta("goose-tool", "read %s" % name, tool=name)
            return {"content": [{"type": "text",
                                 "text": out or "no answer"}],
                    "isError": out is None}
        if name in WRITES:
            if self.spend(name):
                ok, out = do_write(name, args or {})
                self.executed_writes += 1
                _ledger_change(
                    "goose-bridge",
                    "Goose bridge write %s (dashboard-approved): "
                    "%s" % (name, out))
                _delta("goose-tool",
                       "write %s executed (approved)" % name,
                       tool=name, ok=ok)
                return {"content": [{"type": "text", "text": out}],
                        "isError": not ok}
            self.held += 1
            _append(PROPOSALS, {
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "tool": name, "args": args or {},
                "state": "held-no-approval",
                "note": "proposed by the harness leg; NOT "
                        "executed — no live dashboard approval "
                        "covered it"})
            _delta("goose-tool",
                   "write %s HELD (no approval)" % name,
                   tool=name)
            return {"content": [{"type": "text", "text":
                    "Held by the AI Core mediator: '%s' is a "
                    "write action and no live owner approval "
                    "covers it. The proposal was recorded "
                    "(goose/proposals.jsonl); it was NOT "
                    "executed." % name}],
                    "isError": False}
        return {"content": [{"type": "text",
                             "text": "unknown tool: " + name}],
                "isError": True}

    def handle_mcp(self, req):
        mid = req.get("id")
        method = req.get("method", "")
        if method == "initialize":
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": (req.get("params") or {})
                    .get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "aicore-goose-bridge",
                               "version": "1.0"}}}
        if method.startswith("notifications/"):
            return None
        if method == "tools/list":
            tools = [{"name": t["name"],
                      "description": t["description"],
                      "inputSchema": t["inputSchema"]}
                     for t in manifest()]
            _append(BRIDGE_LOG, {
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "event": "tools/list",
                "tools": [t["name"] for t in tools]})
            return {"jsonrpc": "2.0", "id": mid,
                    "result": {"tools": tools}}
        if method == "tools/call":
            p = req.get("params") or {}
            res = self.tool_call(p.get("name") or "",
                                 p.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": mid, "result": res}
        if mid is not None:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32601,
                              "message": "unknown method"}}
        return None

    def handle_admin(self, req):
        method = req.get("method", "")
        if method == "aicore/approve":
            return self.approve(req.get("params") or {})
        if method == "aicore/status":
            with self.lock:
                live = [a for a in self.approvals
                        if a["expires"] > time.time()]
            return {"ok": True, "calls": self.calls,
                    "held": self.held,
                    "executed_writes": self.executed_writes,
                    "live_approvals": len(live),
                    "tools": [t["name"] for t in manifest()],
                    "writes": WRITE_NAMES}
        return {"ok": False, "error": "unknown admin method"}


def _serve_conn(conn, handler):
    buf = b""
    try:
        while True:
            chunk = conn.recv(65536)
            if not chunk:
                break
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                line = line.strip()
                if not line:
                    continue
                try:
                    req = json.loads(line)
                except Exception:
                    continue
                resp = handler(req)
                if resp is not None:
                    conn.sendall((json.dumps(resp) + "\n").encode())
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


def serve():
    os.makedirs(RUN_DIR, exist_ok=True)
    os.makedirs(BRIDGE_RUN_DIR, exist_ok=True)
    try:
        import grp as _grp
        os.chown(BRIDGE_RUN_DIR, -1,
                 _grp.getgrnam("aicore-goose").gr_gid)
        os.chmod(BRIDGE_RUN_DIR, 0o2770)
    except Exception:
        pass
    os.makedirs(GOOSE_DIR, exist_ok=True)
    med = Mediator()
    socks = []
    for path, mode, grp in ((BRIDGE_SOCK, 0o660, "aicore-goose"),
                            (ADMIN_SOCK, 0o600, None)):
        try:
            os.unlink(path)
        except OSError:
            pass
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.bind(path)
        if grp:
            import grp as _grp
            try:
                os.chown(path, -1, _grp.getgrnam(grp).gr_gid)
            except Exception:
                pass
        os.chmod(path, mode)
        s.listen(16)
        socks.append(s)
    print("goose-bridge mediator up: %s + %s"
          % (BRIDGE_SOCK, ADMIN_SOCK), flush=True)

    def loop(sock, handler):
        while True:
            try:
                conn, _ = sock.accept()
            except Exception:
                return
            threading.Thread(target=_serve_conn,
                             args=(conn, handler),
                             daemon=True).start()

    t = threading.Thread(target=loop, args=(socks[1],
                                            med.handle_admin),
                         daemon=True)
    t.start()
    loop(socks[0], med.handle_mcp)
    return 0


# ------------------------------------------------------------------
# stdio shim — Goose's extension process. No logic, no
# privilege: relay lines between stdio and the mediator.
# ------------------------------------------------------------------
def stdio():
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(BRIDGE_SOCK)

    def pump():
        try:
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                sys.stdout.write(chunk.decode("utf-8", "replace"))
                sys.stdout.flush()
        except Exception:
            pass
        os._exit(0)

    threading.Thread(target=pump, daemon=True).start()
    try:
        for line in sys.stdin:
            s.sendall(line.encode())
    except Exception:
        pass
    return 0


# ------------------------------------------------------------------
# render-config — install-layer runs this as root: render the
# locked Goose config from the shipped template (seat endpoint
# from the node's own seat record when it exists).
# ------------------------------------------------------------------
FORBIDDEN = ("developer", "memory", "chatrecall", "todo",
             "topofmind", "extensionmanager",
             "computercontroller", "subagent", "skills",
             "apps", "tutorial", "summon", "orchestrator")
BUILTIN_KIND = {"developer": "builtin", "memory": "builtin"}


def render_config(out_dir):
    seat_host, seat_model = "http://127.0.0.1:11435", "aicore-seat"
    seats = _load_json(os.path.join(
        STATE, "cpp-seats", "seats.json"), None)
    if isinstance(seats, dict):
        for s in (seats.get("seats") or []):
            if isinstance(s, dict) and s.get("always"):
                if s.get("port"):
                    seat_host = "http://127.0.0.1:%d" % s["port"]
                if s.get("model"):
                    seat_model = str(s["model"])
                break
    tools = [t["name"] for t in manifest()]
    lines = []
    lines.append("# AI Core — shipped Goose config (rendered by")
    lines.append("# aicore-goose-bridge render-config at install;")
    lines.append("# root-owned, read-only to the aicore-goose user).")
    lines.append("# BOUNDARY: Goose is the harness leg ONLY — no")
    lines.append("# shell, no files, no memory corpus, no self-")
    lines.append("# modification. Its only tools are the aicore")
    lines.append("# bridge's manifest. Frontier keys: none here —")
    lines.append("# escalation stays in the AI Core router.")
    lines.append("GOOSE_PROVIDER: openai")
    lines.append("GOOSE_MODEL: %s" % seat_model)
    lines.append("GOOSE_MODE: approve")
    lines.append("GOOSE_TELEMETRY_ENABLED: false")
    lines.append("GOOSE_MAX_TURNS: 25")
    lines.append("extensions:")
    for name in FORBIDDEN:
        kind = BUILTIN_KIND.get(name, "platform")
        lines.append("  %s: {type: %s, name: %s, enabled: false,"
                     " bundled: true}" % (name, kind, name))
    lines.append("  aicore:")
    lines.append("    type: stdio")
    lines.append("    name: aicore")
    lines.append('    display_name: "AI Core tools"')
    lines.append("    enabled: true")
    lines.append("    cmd: /usr/bin/python3")
    lines.append("    args: [/usr/libexec/aicore/"
                 "aicore-goose-bridge.py, stdio]")
    lines.append("    env_keys: []")
    lines.append("    envs: {}")
    lines.append("    timeout: 120")
    lines.append("    available_tools: [%s]" % ", ".join(tools))
    os.makedirs(out_dir, exist_ok=True)
    cfg = os.path.join(out_dir, "config.yaml")
    with open(cfg, "w") as f:
        f.write("\n".join(lines) + "\n")
    os.chmod(cfg, 0o644)
    print("GOOSE_CONFIG_RENDERED host=%s model=%s tools=%d "
          "forbidden_disabled=%d"
          % (seat_host, seat_model, len(tools), len(FORBIDDEN)))
    # the seat host rides in the unit's env at install; render
    # it beside the config for install-layer to consume.
    with open(os.path.join(out_dir, "seat-host.txt"), "w") as f:
        f.write(seat_host + "\n")
    return 0


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "stdio":
        return stdio()
    if len(sys.argv) >= 2 and sys.argv[1] == "serve":
        return serve()
    if len(sys.argv) >= 2 and sys.argv[1] == "manifest":
        print(json.dumps(manifest(), indent=1))
        return 0
    if len(sys.argv) >= 3 and sys.argv[1] == "render-config":
        return render_config(sys.argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
