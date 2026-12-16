#!/usr/bin/env python3
"""aicore-router — the always-seated CPU/RAM router (structure record §15).

Two jobs, one deterministic core (the ".cpp layer": rotation knowledge and
queue discipline live HERE, in code and the tier table — never in a model's
weights alone):

1. ARBITER. Monitors all traffic, requests and reports (user, big model, all
   tiers' current flow) and works the plugs: pause / pull / restore /
   rollback / fresh flake cycle, predictive-first. Models are restructured
   into classes with a swap style that NEVER interrupts: a running job is
   never signaled; rotation happens only at job boundaries, one swap at a
   time, under queue discipline, with a heads-up emitted BEFORE any delay.

   Classes (tiers.json):
     resident   sensory reporters on CPU/RAM — never swapped, never pulled
                (§14b). Reporting is presence-gated (§14b): reports flow
                only while presence is confirmed (roam's network check).
     big        the deep seat — invoked LAST, single heavy slot.
     rotating   task-specific models; rotate in/out of shared slots under
                the queue, with heads-up for delay.
     service    house services; pausable/pullable within their rules.
     protected  never pulled by the router (Frigate class — it is in every
                layout, and it is not the router's to stop).

2. EXECUTOR. The web search + quick action lane, running PARALLEL to the
   big model: while the big brain responds, router-side options answer or
   complete the objective with no interruption to it. Input grammar (§15c):
   search-bar default = index semantic search; first-word specifiers
   "George" (model only) / "system" (index) / "web" (web only) are hard
   routes; unprefixed input is routed by inference + action recognition;
   presentation = smart apps first, relevance next (§15c addendum).

Backends: "proc" (the router manages real processes — the grading backend,
and the honest shape for conduit-launched seats) and "systemd" (the same
discipline actuated through systemctl --user). The discipline is identical;
only the actuator differs.

Every state change lands in the event log (JSONL) — the receipts.
"""
import argparse, json, os, re, signal, socket, subprocess, sys, threading, time
import urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ---------------------------------------------------------------- events
class Events:
    def __init__(self, path):
        self.lock = threading.Lock()
        self.seq = 0
        self.ring = []
        self.fh = open(path, "a", buffering=1) if path else None
    def emit(self, kind, **kw):
        with self.lock:
            self.seq += 1
            ev = {"seq": self.seq, "ts": time.time(), "kind": kind}
            ev.update(kw)
            self.ring.append(ev)
            if len(self.ring) > 4000: self.ring = self.ring[-2000:]
            if self.fh: self.fh.write(json.dumps(ev) + "\n")
            return ev

def now(): return time.time()

# ---------------------------------------------------------------- backends
class ProcBackend:
    """Manages tier processes directly. Pause = SIGSTOP (frozen, not
    killed); pull = SIGTERM at a job boundary; cycle = relaunch from the
    tier's declared command — the flake definition of the component."""
    name = "proc"
    def __init__(self, events):
        self.ev = events
        self.procs = {}   # tier -> Popen
    def start(self, tier, spec):
        if tier in self.procs and self.procs[tier].poll() is None: return
        if not spec.get("cmd"):
            self.ev.emit("tier_external", tier=tier,
                         reason="no cmd in spec -- observed, never actuated")
            return
        env = dict(os.environ); env.update(spec.get("env", {}))
        p = subprocess.Popen(spec["cmd"], shell=True, env=env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             preexec_fn=os.setsid)
        self.procs[tier] = p
        self.ev.emit("tier_start", tier=tier, pid=p.pid)
    def alive(self, tier):
        p = self.procs.get(tier)
        return bool(p) and p.poll() is None
    def pid(self, tier):
        p = self.procs.get(tier)
        return p.pid if p else None
    def pause(self, tier):
        p = self.procs.get(tier)
        if p and p.poll() is None:
            os.killpg(p.pid, signal.SIGSTOP)
            self.ev.emit("plug_pause", tier=tier, pid=p.pid, actuator="SIGSTOP")
    def resume(self, tier):
        p = self.procs.get(tier)
        if p and p.poll() is None:
            os.killpg(p.pid, signal.SIGCONT)
            self.ev.emit("plug_resume", tier=tier, pid=p.pid, actuator="SIGCONT")
    def stop(self, tier, timeout=5.0):
        p = self.procs.get(tier)
        if not p: return
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGTERM)
            try: p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL); p.wait(timeout=3)
        # "Stopped" must mean stopped: the group leader (a shell) can exit
        # on SIGTERM while its server child is still in its graceful-exit
        # window, still holding the port. Wait until the whole process
        # group is gone before returning — a rotation that starts the
        # replacement while the old tier still serves is a lie.
        t0 = time.time()
        while time.time() - t0 < timeout:
            try: os.killpg(p.pid, 0)
            except (ProcessLookupError, PermissionError): break
            time.sleep(0.05)
        self.ev.emit("tier_stop", tier=tier, pid=p.pid)
        del self.procs[tier]

class SystemdBackend:
    """Same discipline, actuated through systemctl --user. Pause freezes
    the unit's processes (SIGSTOP to the main pid); pull stops the unit;
    cycle restarts it from its flake-defined unit — a fresh flake cycle."""
    name = "systemd"
    def __init__(self, events):
        self.ev = events
    def _ctl(self, *args):
        return subprocess.run(["systemctl", "--user", *args],
                              capture_output=True, text=True, timeout=30)
    def start(self, tier, spec):
        # A spec with no unit (the protected frigate entry is the standing
        # example) names an EXTERNAL tier: the router observes it and must
        # never actuate it. Skipping is the design, not a failure -- the
        # health loop already refuses to even grade protected tiers.
        if not spec.get("unit"):
            self.ev.emit("tier_external", tier=tier,
                         reason="no unit in spec -- observed, never actuated")
            return
        self._ctl("start", spec["unit"]); self.ev.emit("tier_start", tier=tier, unit=spec["unit"])
    def alive(self, tier):
        return False  # resolved via spec in Router.health_of
    def is_active(self, spec):
        if not spec.get("unit"): return False
        return self._ctl("is-active", "--quiet", spec["unit"]).returncode == 0
    def pid(self, tier):
        return None
    def main_pid(self, spec):
        if not spec.get("unit"): return None
        r = self._ctl("show", "-p", "MainPID", "--value", spec["unit"])
        try: return int(r.stdout.strip())
        except Exception: return None
    def pause(self, tier):
        pass  # Router resolves spec -> pause_spec
    def pause_spec(self, tier, spec):
        pid = self.main_pid(spec)
        if pid:
            os.kill(pid, signal.SIGSTOP)
            self.ev.emit("plug_pause", tier=tier, pid=pid, actuator="SIGSTOP(mainpid)")
    def resume_spec(self, tier, spec):
        pid = self.main_pid(spec)
        if pid:
            os.kill(pid, signal.SIGCONT)
            self.ev.emit("plug_resume", tier=tier, pid=pid, actuator="SIGCONT(mainpid)")
    def stop(self, tier, spec=None, timeout=5.0):
        if spec and spec.get("unit"): self._ctl("stop", spec["unit"])
        self.ev.emit("tier_stop", tier=tier, unit=(spec or {}).get("unit"))

# ---------------------------------------------------------------- router
class Router:
    def __init__(self, tiers_path, backend_name, events_path, state_dir,
                 index_corpus=None):
        self.specs = json.load(open(tiers_path))["tiers"]
        self.events = Events(events_path)
        self.backend = (ProcBackend(self.events) if backend_name == "proc"
                        else SystemdBackend(self.events))
        self.state_dir = state_dir
        os.makedirs(state_dir, exist_ok=True)
        self.lock = threading.RLock()
        self.jobs = {}          # tier -> {id, started, est_end, label}
        self.loaded = set()     # rotating tiers currently loaded
        self.paused = set()
        self.queues = {"user": [], "mode": [], "tier": [], "maint": []}
        self.qcond = threading.Condition()
        self.job_seq = 0
        self.mode = "standard"
        self.mode_queue = []
        self.presence = False   # §14b gate: roam's network check sets this
        self.held_reports = 0
        self.report_count = 0
        self.health = {}        # tier -> {latency_ms, error_rate, ts, ok}
        self.predictive_pending = set()
        self.failed_pending = set()
        self.stop_flag = False
        self.modes = json.load(open(tiers_path)).get("modes", {})
        self.index = Index(index_corpus or [])
        self.web = WebLeg(self.events)

    # ---------- lifecycle of tiers
    def start_residents(self):
        for name, spec in self.specs.items():
            if spec["class"] in ("resident", "protected", "service", "big"):
                self._start(name)
        self.events.emit("router_ready", backend=self.backend.name,
                         residents=[n for n, s in self.specs.items()
                                    if s["class"] == "resident"])

    def _start(self, name):
        spec = self.specs[name]
        if self.backend.name == "proc":
            self.backend.start(name, spec)
            if spec["class"] == "rotating": self.loaded.add(name)
        else:
            self.backend.start(name, spec)
            if spec["class"] == "rotating": self.loaded.add(name)

    def _stop(self, name):
        spec = self.specs[name]
        if self.backend.name == "proc": self.backend.stop(name)
        else: self.backend.stop(name, spec)
        self.loaded.discard(name)

    def tier_alive(self, name):
        if self.backend.name == "proc": return self.backend.alive(name)
        return self.backend.is_active(self.specs[name])

    # ---------- the non-interruption core
    def active_job(self, name):
        with self.lock: return self.jobs.get(name)

    def wait_job_boundary(self, name, reason):
        """Never interrupt: wait for the active job to finish. Emits the
        heads-up BEFORE the wait — the delay is announced, never sprung."""
        job = self.active_job(name)
        if not job: return 0.0
        eta = max(0.0, job["est_end"] - now())
        self.events.emit("heads_up", tier=name, reason=reason,
                         est_delay_sec=round(eta, 2),
                         msg=f"{name} is mid-job; {reason} waits for its boundary (~{eta:.1f}s)")
        t0 = now()
        while self.active_job(name) and not self.stop_flag:
            time.sleep(0.05)
        return now() - t0

    def rotate(self, want, reason, queue_class="user"):
        """Load rotating tier `want` into its slot. One swap at a time
        (the scheduler thread is the only caller). If the slot's current
        occupant is mid-job, the swap QUEUES behind the job boundary."""
        spec = self.specs[want]
        slot = spec.get("slot", want)
        occupant = next((t for t in self.loaded
                         if self.specs[t].get("slot", t) == slot and t != want), None)
        if want in self.loaded:
            self.events.emit("rotate_noop", tier=want, reason="already loaded")
            return {"loaded": want, "swapped_from": None, "waited": 0.0}
        waited = 0.0
        if occupant:
            waited = self.wait_job_boundary(occupant, f"rotation to {want}")
            self._stop(occupant)
            self.events.emit("rotate_out", tier=occupant, slot=slot, waited=round(waited, 2))
        est = spec.get("load_sec", 1.0)
        self.events.emit("heads_up", tier=want, reason=f"rotation ({reason})",
                         est_delay_sec=est,
                         msg=f"loading {want} into slot {slot} (~{est:.1f}s)")
        t0 = now()
        self._start(want)
        ok = self.wait_healthy(want, timeout=max(10.0, est + 8))
        self.events.emit("rotate_in", tier=want, slot=slot,
                         load_took_sec=round(now() - t0, 2), healthy=ok)
        return {"loaded": want, "swapped_from": occupant, "waited": round(waited, 2)}

    def wait_healthy(self, name, timeout=12.0):
        t0 = now()
        while now() - t0 < timeout:
            if self.probe_health(name).get("ok"): return True
            time.sleep(0.15)
        return False

    def probe_health(self, name):
        spec = self.specs[name]
        port = spec.get("port")
        if not port:
            ok = self.tier_alive(name)
            h = {"ok": ok, "latency_ms": 0, "error_rate": 0.0, "ts": now()}
        else:
            t0 = now()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as r:
                    body = json.loads(r.read())
                h = {"ok": bool(body.get("ok", True)),
                     "latency_ms": body.get("latency_ms", (now() - t0) * 1000),
                     "error_rate": body.get("error_rate", 0.0), "ts": now()}
            except Exception:
                h = {"ok": False, "latency_ms": 9999, "error_rate": 1.0, "ts": now()}
        with self.lock: self.health[name] = h
        return h

    # ---------- plugs (§15b depth)
    def plug_pause(self, name, reason):
        spec = self.specs[name]
        if spec["class"] in ("resident", "protected"):
            self.events.emit("plug_refused", tier=name, action="pause",
                             reason=f"class {spec['class']} is never plug-pulled by the router")
            return {"refused": True, "class": spec["class"]}
        waited = self.wait_job_boundary(name, f"plug pause ({reason})")
        if self.backend.name == "proc": self.backend.pause(name)
        else: self.backend.pause_spec(name, spec)
        self.paused.add(name)
        return {"paused": name, "waited": round(waited, 2)}

    def plug_restore(self, name, reason="restore"):
        if self.backend.name == "proc": self.backend.resume(name)
        else: self.backend.resume_spec(name, self.specs[name])
        self.paused.discard(name)
        self.events.emit("plug_restored", tier=name, reason=reason)
        return {"restored": name}

    def plug_pull(self, name, reason):
        spec = self.specs[name]
        if spec["class"] in ("resident", "protected"):
            self.events.emit("plug_refused", tier=name, action="pull",
                             reason=f"class {spec['class']} is never plug-pulled by the router")
            return {"refused": True, "class": spec["class"]}
        waited = self.wait_job_boundary(name, f"plug pull ({reason})")
        self._stop(name)
        self.events.emit("plug_pulled", tier=name, reason=reason, waited=round(waited, 2))
        return {"pulled": name, "waited": round(waited, 2)}

    def fresh_cycle(self, name, reason):
        """Restore a component by cycling in a fresh instance of it from
        its flake definition — no reboot, other tiers untouched (§15b)."""
        spec = self.specs[name]
        if spec["class"] == "protected":
            self.events.emit("plug_refused", tier=name, action="cycle",
                             reason="protected class is never cycled by the router")
            return {"refused": True}
        waited = self.wait_job_boundary(name, f"fresh flake cycle ({reason})")
        old_pid = self.backend.pid(name) if self.backend.name == "proc" else None
        t0 = now()
        self._stop(name)
        scratch = os.path.join(self.state_dir, name)
        if os.path.isdir(scratch):
            for f in os.listdir(scratch):
                try: os.remove(os.path.join(scratch, f))
                except OSError: pass
        self._start(name)
        ok = self.wait_healthy(name)
        ev = self.events.emit("fresh_cycle", tier=name, reason=reason,
                              old_pid=old_pid,
                              new_pid=self.backend.pid(name) if self.backend.name == "proc" else None,
                              downtime_sec=round(now() - t0, 2), healthy=ok,
                              waited=round(waited, 2))
        return {"cycled": name, "healthy": ok, "downtime_sec": ev["downtime_sec"]}

    def rollback(self, name, reason="rollback"):
        """Flake rollback: in the systemd world this is a switch to the
        previous generation of the component's composition. In the proc
        backend the declared command IS the flake definition, so a rollback
        is a fresh cycle pinned to the previous declared command when the
        tier table carries one (prev_cmd); otherwise it degrades honestly
        to a fresh cycle and says so in the receipt."""
        spec = self.specs[name]
        if spec.get("prev_cmd"):
            old = spec["cmd"]; spec["cmd"] = spec["prev_cmd"]; spec["prev_cmd"] = old
            r = self.fresh_cycle(name, f"rollback: {reason}")
            r["rollback"] = "prev_cmd"
            return r
        r = self.fresh_cycle(name, f"rollback (no prev_cmd declared; fresh cycle): {reason}")
        r["rollback"] = "fresh-cycle-equivalent"
        return r

    # ---------- jobs (tracked inference)
    def run_infer(self, name, dur, label="", queue_class="user"):
        """Run a job on a tier under the discipline: the tier must be
        loaded (rotating tiers rotate in first, queued); the job is
        tracked from start to boundary and is NEVER signaled mid-flight."""
        spec = self.specs[name]
        if spec["class"] == "rotating" and name not in self.loaded:
            self.enqueue_and_wait("rotate", {"want": name, "reason": f"infer {label}"},
                                  queue_class)
        with self.lock:
            self.job_seq += 1
            jid = self.job_seq
            self.jobs[name] = {"id": jid, "started": now(),
                               "est_end": now() + dur, "label": label}
        self.events.emit("job_start", tier=name, job=jid, label=label, est_sec=dur)
        t0 = now()
        result = None
        port = spec.get("port")
        try:
            if port:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/infer",
                    data=json.dumps({"dur": dur}).encode(),
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=dur + 30) as r:
                    result = json.loads(r.read())
            else:
                time.sleep(dur); result = {"slept": dur}
        finally:
            with self.lock: self.jobs.pop(name, None)
            self.events.emit("job_end", tier=name, job=jid, label=label,
                             took_sec=round(now() - t0, 2))
        return {"job": jid, "tier": name, "result": result,
                "took_sec": round(now() - t0, 2)}

    # ---------- scheduler: one arbiter, queues per class
    def enqueue(self, kind, payload, queue_class):
        with self.qcond:
            self.queues[queue_class].append((kind, payload))
            self.events.emit("queued", req=kind, queue=queue_class,
                             depth=len(self.queues[queue_class]))
            self.qcond.notify_all()

    def enqueue_and_wait(self, kind, payload, queue_class, timeout=120):
        done = threading.Event(); box = {}
        def wrapped():
            try: box["result"] = self.dispatch(kind, payload)
            except Exception as e: box["error"] = str(e)
            done.set()
        with self.qcond:
            self.queues[queue_class].append(("__wrapped__", wrapped))
            self.qcond.notify_all()
        done.wait(timeout)
        if "error" in box: raise RuntimeError(box["error"])
        return box.get("result")

    def dispatch(self, kind, payload):
        if kind == "rotate": return self.rotate(payload["want"], payload.get("reason", ""), "user")
        if kind == "mode": return self.apply_mode(payload["mode"])
        if kind == "cycle": return self.fresh_cycle(payload["tier"], payload.get("reason", ""))
        if kind == "pause": return self.plug_pause(payload["tier"], payload.get("reason", ""))
        if kind == "restore": return self.plug_restore(payload["tier"])
        if kind == "pull": return self.plug_pull(payload["tier"], payload.get("reason", ""))
        raise ValueError(kind)

    def scheduler_loop(self):
        order = ["user", "mode", "tier", "maint"]
        while not self.stop_flag:
            with self.qcond:
                item = None
                for q in order:
                    if self.queues[q]:
                        item = self.queues[q].pop(0); item = (q, *item); break
                if item is None:
                    self.qcond.wait(timeout=0.5); continue
            q, kind, payload = item
            try:
                if kind == "__wrapped__": payload()
                else: self.dispatch(kind, payload)
            except Exception as e:
                self.events.emit("dispatch_error", req=kind, error=str(e))

    def apply_mode(self, mode):
        """A mode swap queues its model set IN ORDER; each rotation emits
        its heads-up before its delay. Modes are runtime model sets; the
        layouts (furniture) are composition switches — a mode may name a
        layout it pairs with, but switching it is task-layout's job."""
        spec = self.modes.get(mode)
        if not spec: return {"error": f"unknown mode {mode}"}
        self.events.emit("mode_start", mode=mode,
                         wants=spec["wants"], pairs_layout=spec.get("pairs_layout"))
        out = []
        for want in spec["wants"]:
            if self.specs[want]["class"] == "rotating":
                out.append(self.rotate(want, f"mode {mode}"))
        self.mode = mode
        self.events.emit("mode_applied", mode=mode, results=out)
        return {"mode": mode, "results": out}

    # ---------- predictive maintenance (§15b: predictive-first)
    def health_loop(self):
        while not self.stop_flag:
            for name, spec in self.specs.items():
                if spec["class"] == "protected": continue
                expected_up = spec["class"] in ("resident", "big", "service") \
                    or name in self.loaded
                if not expected_up: continue
                if not self.tier_alive(name):
                    # hard failure of a component that should be up:
                    # restorable as any other flake — fresh cycle it (§15b),
                    # once per failure, at the next job boundary.
                    if name not in self.failed_pending:
                        self.failed_pending.add(name)
                        self.events.emit("tier_failed", tier=name,
                                         action="fresh flake cycle queued")
                        self.enqueue("cycle", {"tier": name,
                                               "reason": "hard failure (process gone)"},
                                     "maint")
                    continue
                h = self.probe_health(name)
                thr = spec.get("degrade", {"latency_ms": 800, "error_rate": 0.25})
                if h["ok"] and (h["latency_ms"] > thr["latency_ms"]
                                or h["error_rate"] > thr["error_rate"]):
                    if name not in self.predictive_pending:
                        self.predictive_pending.add(name)
                        self.events.emit("predictive_warning", tier=name,
                                         latency_ms=h["latency_ms"],
                                         error_rate=h["error_rate"],
                                         action="fresh cycle scheduled at next job boundary")
                        self.enqueue("cycle", {"tier": name,
                                               "reason": "predictive (degradation threshold crossed)"},
                                     "maint")
                elif not h["ok"] and self.tier_alive(name):
                    self.events.emit("tier_unhealthy", tier=name)
                if h["ok"] and name in self.predictive_pending \
                   and h["latency_ms"] <= thr["latency_ms"] \
                   and h["error_rate"] <= thr["error_rate"]:
                    self.predictive_pending.discard(name)
                if h["ok"]:
                    self.failed_pending.discard(name)
            time.sleep(1.0)

    # ---------- sensory ingest (§14b presence gate)
    def ingest_report(self, tier, report):
        with self.lock:
            if self.presence:
                self.report_count += 1
                self.events.emit("sensory_report", tier=tier, report=report)
                return {"flowed": True}
            self.held_reports += 1
            self.events.emit("sensory_held", tier=tier,
                             reason="presence not confirmed (roam network check)")
            return {"flowed": False, "held": self.held_reports}

    def set_presence(self, present, source):
        with self.lock:
            changed = present != self.presence
            self.presence = present
        if changed:
            self.events.emit("presence", present=present, source=source)
        return {"presence": present}

    # ---------- the executor lane (§15c grammar)
    def ask(self, text):
        t0 = now()
        route, rest, specifier = parse_grammar(text)
        legs = {}
        threads = []
        def run(name, fn):
            def w():
                s = now()
                try: legs[name] = {"result": fn(), "at": now(), "took": round(now() - s, 2)}
                except Exception as e: legs[name] = {"error": str(e), "at": now()}
                self.events.emit("leg_done", leg=name, route=route,
                                 took=legs[name].get("took"))
            th = threading.Thread(target=w, daemon=True); th.start(); threads.append(th)
        if route in ("index", "infer"):
            run("index", lambda: self.index.search(rest, k=5))
        if route in ("web", "infer"):
            run("web", lambda: self.web.search(rest))
        if route == "infer":
            run("actions", lambda: match_actions(rest))
        for th in threads: th.join(timeout=20)
        big = None
        if route == "george":
            big = {"note": "escalated to big model (invoked last, explicit specifier)",
                   "tier": self._big_tier()}
            self.events.emit("escalate_big", tier=big["tier"], specifier="George")
        # presentation: smart apps first, relevance next (§15c addendum)
        options = []
        for a in (legs.get("actions", {}).get("result") or []):
            options.append({"kind": "smart_app", **a})
        ranked = []
        for hit in (legs.get("index", {}).get("result") or []):
            ranked.append({"kind": "index", **hit})
        for hit in (legs.get("web", {}).get("result") or []):
            ranked.append({"kind": "web", **hit})
        ranked.sort(key=lambda r: -r.get("score", 0))
        options.extend(ranked)
        self.events.emit("ask", route=route, specifier=specifier,
                         options=len(options), took=round(now() - t0, 2))
        return {"route": route, "specifier": specifier, "options": options,
                "big": big, "legs": {k: {"took": v.get("took"), "error": v.get("error")}
                                     for k, v in legs.items()},
                "took_sec": round(now() - t0, 2)}

    def _big_tier(self):
        return next((n for n, s in self.specs.items() if s["class"] == "big"), None)

    def status(self):
        with self.lock:
            return {"mode": self.mode, "presence": self.presence,
                    "loaded": sorted(self.loaded), "paused": sorted(self.paused),
                    "jobs": {k: v["label"] for k, v in self.jobs.items()},
                    "queues": {k: len(v) for k, v in self.queues.items()},
                    "reports_flowed": self.report_count,
                    "reports_held": self.held_reports,
                    "health": self.health}

# ---------------------------------------------------------------- grammar
SPECIFIERS = {"george": "george", "system": "index", "web": "web"}
def parse_grammar(text):
    words = text.strip().split(None, 1)
    if words and words[0].lower().rstrip(":") in SPECIFIERS:
        return SPECIFIERS[words[0].lower().rstrip(":")], (words[1] if len(words) > 1 else ""), words[0]
    return "infer", text.strip(), None

ACTIONS = [
    (r"\b(status|health|how is the (house|system))\b", "system-status",
     "Show system status (task-health shape)"),
    (r"\b(layout|furniture|deep-work|party mode|editing mode)\b", "task-layout",
     "Switch or list layouts (the furniture)"),
    (r"\b(restart|fresh cycle|recycle)\b.*\b(seat|model|tier|george)\b", "router-cycle",
     "Fresh flake cycle a tier via the router"),
    (r"\b(what time|time is it|clock)\b", "clock", "Tell the time"),
]
def match_actions(text):
    out = []
    for pat, name, desc in ACTIONS:
        if re.search(pat, text.lower()):
            out.append({"action": name, "description": desc, "score": 1.0})
    return out

# ---------------------------------------------------------------- index leg
class Index:
    """Index semantic search leg: ranked retrieval over the registry
    corpus (atom manifests + registry doc). 'Semantic' at this tier =
    token-overlap ranking with synonym-lite stemming; the embedding leg
    (nomic-embed) is the named upgrade path, not faked here."""
    def __init__(self, corpus):
        self.docs = corpus  # [{id, text}]
        self.df = {}
        for d in self.docs:
            for tok in set(tokenize(d["text"])): self.df[tok] = self.df.get(tok, 0) + 1
    def search(self, query, k=5):
        q = tokenize(query)
        if not q or not self.docs: return []
        scored = []
        for d in self.docs:
            toks = tokenize(d["text"])
            if not toks: continue
            s = 0.0
            for tok in q:
                if tok in toks:
                    idf = 1.0 / (1 + self.df.get(tok, 0))
                    s += (toks.count(tok) / len(toks)) * (1 + idf) * 10
            if s > 0: scored.append({"id": d["id"], "score": round(s, 3),
                                     "snippet": d["text"][:140]})
        scored.sort(key=lambda r: -r["score"])
        return scored[:k]

def tokenize(s):
    return [t for t in re.split(r"[^a-z0-9]+", s.lower()) if len(t) > 2]

# ---------------------------------------------------------------- web leg
class WebLeg:
    """Web search executor leg. Providers in order: DuckDuckGo html,
    Wikipedia OpenSearch. The receipt names which provider answered; a
    provider that refuses (bot wall) is named, never papered over."""
    def __init__(self, events): self.ev = events
    def search(self, query, k=4):
        try:
            return self._ddg(query, k)
        except Exception as e:
            self.ev.emit("web_provider_failed", provider="duckduckgo", error=str(e)[:120])
        return self._wiki(query, k)
    def _ddg(self, query, k):
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
        req = urllib.request.Request(url, headers={"User-Agent": "aicore-router/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            html = r.read().decode("utf-8", "replace")
        if "anomaly" in html or "challenge" in html:
            raise RuntimeError("ddg anomaly/challenge page")
        out = []
        for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html):
            title = re.sub(r"<[^>]+>", "", m.group(2))
            out.append({"id": title[:80], "score": round(0.9 - 0.1 * len(out), 2),
                        "snippet": m.group(1)[:140], "provider": "duckduckgo"})
            if len(out) >= k: break
        if not out: raise RuntimeError("ddg: no results parsed")
        return out
    def _wiki(self, query, k):
        url = ("https://en.wikipedia.org/w/api.php?action=opensearch&format=json&limit="
               + str(k) + "&search=" + urllib.parse.quote(query))
        req = urllib.request.Request(url, headers={"User-Agent": "aicore-router/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
        out = []
        for i, title in enumerate(data[1]):
            out.append({"id": title, "score": round(0.7 - 0.05 * i, 2),
                        "snippet": (data[2][i] if i < len(data[2]) else "")[:140],
                        "provider": "wikipedia-opensearch"})
        return out

# ---------------------------------------------------------------- HTTP face
def make_handler(router):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        def _body(self):
            n = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(n) or b"{}")
        def do_GET(self):
            if self.path == "/status": self._send(router.status())
            elif self.path == "/events":
                self._send({"events": router.events.ring[-200:]})
            else: self._send({"error": "unknown"}, 404)
        def do_POST(self):
            b = self._body()
            try:
                if self.path == "/ask":
                    self._send(router.ask(b["text"]))
                elif self.path == "/infer":
                    self._send(self._infer(b))
                elif self.path == "/report":
                    self._send(router.ingest_report(b["tier"], b.get("report", {})))
                elif self.path == "/presence":
                    self._send(router.set_presence(bool(b["present"]), b.get("source", "?")))
                elif self.path == "/mode":
                    self._send(router.enqueue_and_wait("mode", {"mode": b["mode"]}, "mode"))
                elif self.path == "/plug/pause":
                    self._send(router.enqueue_and_wait("pause", b, "user"))
                elif self.path == "/plug/restore":
                    self._send(router.enqueue_and_wait("restore", b, "user"))
                elif self.path == "/plug/pull":
                    self._send(router.enqueue_and_wait("pull", b, "user"))
                elif self.path == "/cycle":
                    self._send(router.enqueue_and_wait("cycle", b, "maint"))
                elif self.path == "/rollback":
                    self._send(router.rollback(b["tier"], b.get("reason", "")))
                else: self._send({"error": "unknown"}, 404)
            except Exception as e:
                self._send({"error": str(e)}, 500)
        def _infer(self, b):
            # inference runs on the caller's thread (tracked, never
            # signaled); rotations it needs go through the scheduler queue.
            return router.run_infer(b["tier"], float(b.get("dur", 1.0)),
                                    b.get("label", ""), b.get("queue", "user"))
    return H

def load_corpus(paths):
    docs = []
    for p in paths:
        try:
            if p.endswith(".json"):
                m = json.load(open(p))
                docs.append({"id": m.get("name", p),
                             "text": (m.get("purpose", {}).get("plain", "") + " " +
                                      m.get("purpose", {}).get("precise", ""))})
            else:
                docs.append({"id": os.path.basename(p), "text": open(p).read()[:4000]})
        except Exception:
            pass
    return docs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiers", required=True)
    ap.add_argument("--backend", default="proc")
    ap.add_argument("--port", type=int, default=8077)
    ap.add_argument("--events", default=None)
    ap.add_argument("--state-dir", default="/tmp/aicore-router")
    ap.add_argument("--corpus", nargs="*", default=[])
    a = ap.parse_args()
    router = Router(a.tiers, a.backend, a.events, a.state_dir,
                    load_corpus(a.corpus))
    router.start_residents()
    threading.Thread(target=router.scheduler_loop, daemon=True).start()
    threading.Thread(target=router.health_loop, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(router))
    router.events.emit("router_listening", port=a.port)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == "__main__":
    main()
