#!/usr/bin/env python3
"""Grade the router against the §15 acceptance properties, with receipts.

Runs routerd (proc backend) against REAL mock-tier processes and checks:
  (presence) §14b gate: sensory reports flow only when presence confirmed
  (a) non-interruption under contention (no tier is signaled mid-job;
      resident + protected tiers are never touched)
  (b) per-mode queuing: mode swaps apply in order, never interleave, and
      every rotation's heads-up precedes its load
  (c) plug pause/pull: pause freezes (heartbeat stalls), restore resumes;
      resident/protected plugs are refused
  (d) fresh flake cycle: a killed tier is cycled back by the router with
      no reboot and no other tier disturbed; a DEGRADING tier draws a
      predictive warning BEFORE failure and its cycle waits for the job
      boundary
  (e) the parallel lane + §15c grammar: a web result lands while a big
      model job is still in flight; first-word specifiers are hard
      routes; big model is invoked only on the George specifier

Usage: grade_router.py <tree-root> <workdir>
Writes <workdir>/grade-summary.json and prints GRADE lines.
"""
import json, os, signal, subprocess, sys, threading, time
import urllib.request

ROOT, WORK = sys.argv[1], sys.argv[2]
os.makedirs(WORK, exist_ok=True)
PY = sys.executable
MOCK = os.path.join(ROOT, "atoms/router/tests/mock_tier.py")
ROUTERD = os.path.join(ROOT, "atoms/router/routerd.py")
# Unique port block per run + a cleanup pass: mock tiers are setsid
# orphans if a previous run died mid-flight, and a leftover mock bound to
# a port makes every later receipt a lie (learned on the first VM run:
# the router was blamed for a contaminated port table).
BASE = 19100 + (os.getpid() % 300) * 10
def reap_orphans():
    try:
        subprocess.run(["pkill", "-9", "-f", f"mock_tier.py .* {WORK}/tiers"],
                       capture_output=True)
    except FileNotFoundError:
        pass  # no procps in this shell — a fresh workdir has no orphans
reap_orphans()

def tier_cmd(name, port, boot=0.0):
    wd = os.path.join(WORK, "tiers", name)
    return f"{PY} {MOCK} {name} {port} {wd} {boot}"

TIERS = {
    "tiers": {
        "sense-ear":   {"class": "resident", "cmd": tier_cmd("sense-ear", BASE+1),
                        "port": BASE+1, "degrade": {"latency_ms": 800, "error_rate": 0.25}},
        "door-chat":   {"class": "resident", "cmd": tier_cmd("door-chat", BASE+2),
                        "port": BASE+2, "degrade": {"latency_ms": 800, "error_rate": 0.25}},
        "big-brain":   {"class": "big", "cmd": tier_cmd("big-brain", BASE+3),
                        "port": BASE+3, "load_sec": 0.5,
                        "degrade": {"latency_ms": 4000, "error_rate": 0.25}},
        "task-alpha":  {"class": "rotating", "slot": "pool",
                        "cmd": tier_cmd("task-alpha", BASE+4, 0.8), "port": BASE+4,
                        "load_sec": 0.8, "degrade": {"latency_ms": 800, "error_rate": 0.25}},
        "task-beta":   {"class": "rotating", "slot": "pool",
                        "cmd": tier_cmd("task-beta", BASE+5, 0.8), "port": BASE+5,
                        "load_sec": 0.8, "degrade": {"latency_ms": 800, "error_rate": 0.25}},
        "task-gamma":  {"class": "rotating", "slot": "solo",
                        "cmd": tier_cmd("task-gamma", BASE+6, 0.8), "port": BASE+6,
                        "load_sec": 0.8, "degrade": {"latency_ms": 800, "error_rate": 0.25}},
        "svc-dash":    {"class": "service", "cmd": tier_cmd("svc-dash", BASE+7),
                        "port": BASE+7, "degrade": {"latency_ms": 800, "error_rate": 0.25}},
        "frigate-mock": {"class": "protected", "cmd": tier_cmd("frigate-mock", BASE+8),
                         "port": BASE+8},
    },
    "modes": {
        "alpha-mode": {"wants": ["task-alpha"]},
        "beta-mode":  {"wants": ["task-beta"]},
        "gamma-mode": {"wants": ["task-gamma"]},
    },
}
tiers_path = os.path.join(WORK, "tiers-test.json")
json.dump(TIERS, open(tiers_path, "w"), indent=1)
events_path = os.path.join(WORK, "events.jsonl")
state_dir = os.path.join(WORK, "router-state")

corpus = []
import glob
for p in sorted(glob.glob(os.path.join(ROOT, "atoms/*/manifest.json"))):
    corpus.append(p)
corpus.append(os.path.join(ROOT, "FLAKE-REGISTRY.md"))

RPORT = BASE
proc = subprocess.Popen(
    [PY, ROUTERD, "--tiers", tiers_path, "--backend", "proc",
     "--port", str(RPORT), "--events", events_path,
     "--state-dir", state_dir, "--corpus", *corpus],
    stdout=open(os.path.join(WORK, "routerd.out"), "w"),
    stderr=subprocess.STDOUT)

def call(path, body=None, timeout=60):
    if body is None:
        with urllib.request.urlopen(f"http://127.0.0.1:{RPORT}{path}", timeout=timeout) as r:
            return json.loads(r.read())
    req = urllib.request.Request(f"http://127.0.0.1:{RPORT}{path}",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

def events():
    try: return [json.loads(l) for l in open(events_path) if l.strip()]
    except FileNotFoundError: return []

def evs(kind, **match):
    return [e for e in events() if e["kind"] == kind
            and all(e.get(k) == v for k, v in match.items())]

def wait_for(pred, timeout=25, what="condition"):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pred(): return True
        time.sleep(0.1)
    raise AssertionError(f"timeout waiting for {what}")

def tier_pid(name):
    return json.load(open(os.path.join(WORK, "tiers", name, "ready")))

def signals_of(name):
    p = os.path.join(WORK, "tiers", name, "signals.log")
    if not os.path.exists(p): return []
    return [l.strip() for l in open(p) if l.strip()]

def heartbeat(name):
    return int(open(os.path.join(WORK, "tiers", name, "heartbeat")).read())

RESULTS = []
def grade(prop, ok, evidence):
    RESULTS.append({"property": prop, "pass": bool(ok), "evidence": evidence})
    print(f"GRADE {prop}: {'PASS' if ok else 'FAIL'} — {evidence}", flush=True)

try:
    wait_for(lambda: evs("router_listening"), 20, "router listening")
    wait_for(lambda: call("/status")["loaded"] is not None, 10, "status")
    time.sleep(1.0)
    # boot sanity: the pid in each tier's ready file must be the pid the
    # ROUTER started (tier_start event) — otherwise the port table is
    # contaminated by an orphan and no receipt below means anything.
    for nm in ("sense-ear", "door-chat", "big-brain", "svc-dash", "frigate-mock"):
        started = evs("tier_start", tier=nm)
        # the router starts tiers via a shell: tier_start's pid is the
        # process-GROUP leader, the ready file holds the server's own pid
        # inside that group. Contamination = the ready pid lives in a
        # DIFFERENT group (an orphan from a dead run serving the port).
        assert started and os.getpgid(tier_pid(nm)) == started[0]["pid"], \
            f"port-table contamination on {nm}: router group {started}, ready pid {tier_pid(nm)}"
    resident_pid0 = tier_pid("sense-ear")
    frigate_pid0 = tier_pid("frigate-mock")

    # ---------- presence gate (§14b)
    r1 = call("/report", {"tier": "sense-ear", "report": {"heard": "door"}})
    call("/presence", {"present": True, "source": "roam network check (test)"})
    r2 = call("/report", {"tier": "sense-ear", "report": {"heard": "door"}})
    grade("presence-gate", r1.get("flowed") is False and r2.get("flowed") is True,
          f"presence off -> flowed={r1.get('flowed')}; roam confirms presence -> flowed={r2.get('flowed')}")

    # ---------- (a) non-interruption under contention
    box = {}
    def alpha_job():
        box["alpha"] = call("/infer", {"tier": "task-alpha", "dur": 4.0, "label": "alpha-long"})
    th = threading.Thread(target=alpha_job); th.start()
    wait_for(lambda: evs("job_start", tier="task-alpha"), 15, "alpha job start")
    # contention while alpha is mid-job: sensory burst + an ask + a rotation demand
    for i in range(3):
        call("/report", {"tier": "sense-ear", "report": {"burst": i}})
    askr = call("/ask", {"text": "system flake registry"})
    beta_box = {}
    def beta_job():
        beta_box["beta"] = call("/infer", {"tier": "task-beta", "dur": 1.0, "label": "beta-after-rotation"})
    bth = threading.Thread(target=beta_job); bth.start()
    th.join(30); bth.join(30)
    je = evs("job_end", tier="task-alpha")[0]
    ro = evs("rotate_out", tier="task-alpha")
    alpha_sigs = signals_of("task-alpha")
    first_sig_ts = float(alpha_sigs[0].split()[0]) if alpha_sigs else None
    ok_a = (box["alpha"]["result"]["slept"] == 4.0
            and ro and ro[0]["ts"] >= je["ts"] - 0.05
            and (first_sig_ts is None or first_sig_ts >= je["ts"] - 0.1)
            and beta_box["beta"]["result"]["slept"] == 1.0
            and tier_pid("sense-ear") == resident_pid0
            and signals_of("sense-ear") == []
            and tier_pid("frigate-mock") == frigate_pid0
            and signals_of("frigate-mock") == [])
    grade("a-non-interruption", ok_a,
          f"alpha job_end ts={je['ts']:.2f}; rotate_out ts={ro[0]['ts']:.2f} (after boundary); "
          f"alpha first signal ts={first_sig_ts}; beta job done after queued rotation; "
          f"resident pid stable={tier_pid('sense-ear')==resident_pid0}, resident signals={signals_of('sense-ear')}; "
          f"protected pid stable={tier_pid('frigate-mock')==frigate_pid0}, protected signals={signals_of('frigate-mock')}")

    # ---------- (b) per-mode queuing + heads-up before delay
    seq_before = len(events())
    mbox = {}
    def fire_mode(nm, key):
        mbox[key] = call("/mode", {"mode": nm})
    t1 = threading.Thread(target=fire_mode, args=("alpha-mode", "m1"))
    t2 = threading.Thread(target=fire_mode, args=("gamma-mode", "m2"))
    t1.start(); t2.start(); t1.join(40); t2.join(40)
    ev = events()[seq_before:]
    starts = [i for i, e in enumerate(ev) if e["kind"] == "mode_start"]
    applied = [i for i, e in enumerate(ev) if e["kind"] == "mode_applied"]
    noninterleave = len(starts) == 2 and len(applied) == 2 and starts[1] > applied[0]
    headsup_ok = True
    for e in ev:
        if e["kind"] == "rotate_in":
            prior = [h for h in ev if h["kind"] == "heads_up" and h.get("tier") == e["tier"]
                     and h["seq"] < e["seq"]]
            if not prior: headsup_ok = False
    grade("b-mode-queue", noninterleave and headsup_ok,
          f"two concurrent mode swaps applied without interleave={noninterleave}; "
          f"every rotate_in preceded by a heads_up for its tier={headsup_ok}")

    # ---------- (c) plug pause / pull
    call("/infer", {"tier": "task-gamma", "dur": 0.5, "label": "gamma-warm"})
    hb0 = heartbeat("svc-dash")
    time.sleep(0.35); hb1 = heartbeat("svc-dash")
    pr = call("/plug/pause", {"tier": "svc-dash", "reason": "grade: make room"})
    hb2 = heartbeat("svc-dash")
    time.sleep(0.6); hb3 = heartbeat("svc-dash")
    call("/plug/restore", {"tier": "svc-dash"})
    time.sleep(0.35); hb4 = heartbeat("svc-dash")
    refused = call("/plug/pause", {"tier": "sense-ear", "reason": "grade: must refuse"})
    refused2 = call("/plug/pull", {"tier": "frigate-mock", "reason": "grade: must refuse"})
    pull = call("/plug/pull", {"tier": "task-gamma", "reason": "grade: pull idle tier"})
    ok_c = (hb1 > hb0 and hb3 == hb2 and hb4 > hb3
            and refused.get("refused") is True and refused2.get("refused") is True
            and pull.get("pulled") == "task-gamma")
    grade("c-plug-pause-pull", ok_c,
          f"heartbeat running {hb0}->{hb1}, frozen during pause {hb2}=={hb3}, resumed {hb4}>{hb3}; "
          f"resident pause refused={refused.get('refused')}; protected pull refused={refused2.get('refused')}; "
          f"idle rotating pull={pull.get('pulled')}")

    # ---------- (d) fresh flake cycle: hard failure, then predictive
    call("/infer", {"tier": "task-gamma", "dur": 0.5, "label": "gamma-reload"})
    g_pid_dead = tier_pid("task-gamma")
    os.kill(g_pid_dead, signal.SIGKILL)
    wait_for(lambda: evs("tier_failed", tier="task-gamma"), 15, "tier_failed event")
    wait_for(lambda: evs("fresh_cycle", tier="task-gamma"), 30, "fresh cycle of killed tier")
    fc = evs("fresh_cycle", tier="task-gamma")[-1]
    wait_for(lambda: call("/status")["health"].get("task-gamma", {}).get("ok"), 15, "gamma healthy again")
    others_ok = (tier_pid("sense-ear") == resident_pid0
                 and tier_pid("frigate-mock") == frigate_pid0)
    grade("d1-fresh-cycle-on-failure",
          fc["new_pid"] != g_pid_dead and fc["healthy"] and others_ok,
          f"killed pid {g_pid_dead} -> fresh_cycle new_pid={fc['new_pid']} healthy={fc['healthy']} "
          f"downtime={fc['downtime_sec']}s; resident+protected pids untouched={others_ok}; no reboot (harness + router never restarted)")

    # predictive: degrade alpha (pinned to its current pid), run a job,
    # warning must precede failure and the cycle must wait for the boundary
    call("/mode", {"mode": "alpha-mode"})
    a_pid = tier_pid("task-alpha")
    ctl = os.path.join(WORK, "tiers", "task-alpha", "control.json")
    json.dump({"latency_ms": 5000, "only_pid": a_pid}, open(ctl, "w"))
    wait_for(lambda: evs("predictive_warning", tier="task-alpha"), 20, "predictive warning")
    warn = evs("predictive_warning", tier="task-alpha")[-1]
    abox = {}
    def alpha_job2():
        abox["r"] = call("/infer", {"tier": "task-alpha", "dur": 3.0, "label": "alpha-degraded-job"})
    ath = threading.Thread(target=alpha_job2); ath.start()
    wait_for(lambda: evs("job_start", tier="task-alpha", label="alpha-degraded-job"), 15, "degraded job start")
    ath.join(30)
    wait_for(lambda: [e for e in evs("fresh_cycle", tier="task-alpha")
                      if e.get("reason", "").startswith("predictive")], 30, "predictive cycle")
    pfc = [e for e in evs("fresh_cycle", tier="task-alpha")
           if e.get("reason", "").startswith("predictive")][-1]
    je2 = [e for e in evs("job_end", tier="task-alpha") if e.get("label") == "alpha-degraded-job"][-1]
    grade("d2-predictive-cycle",
          warn["ts"] < je2["ts"] and pfc["ts"] >= je2["ts"] - 0.05 and pfc["healthy"],
          f"predictive_warning ts={warn['ts']:.2f} BEFORE any failure; job ran to boundary ts={je2['ts']:.2f}; "
          f"predictive fresh_cycle ts={pfc['ts']:.2f} (>= boundary), healthy={pfc['healthy']}, new pid={pfc['new_pid']} vs degraded pid={a_pid}")

    # ---------- (e) parallel lane + grammar
    esc0 = len(evs("escalate_big"))
    bbox = {}
    def big_job():
        bbox["r"] = call("/infer", {"tier": "big-brain", "dur": 5.0, "label": "big-think"})
    n_web_before = len(evs("leg_done", leg="web"))
    bth2 = threading.Thread(target=big_job); bth2.start()
    wait_for(lambda: evs("job_start", tier="big-brain"), 15, "big job start")
    web_ask = call("/ask", {"text": "web router queue discipline"})
    bth2.join(30)
    bj = evs("job_start", tier="big-brain")[-1]
    be = evs("job_end", tier="big-brain")[-1]
    # the web leg belonging to THIS ask (later asks run their own legs)
    web_done = evs("leg_done", leg="web")[n_web_before]
    overlap = bj["ts"] < web_done["ts"] < be["ts"]
    g_ask = call("/ask", {"text": "George what is the plan"})
    s_ask = call("/ask", {"text": "system flake registry"})
    t_ask = call("/ask", {"text": "what time is it"})
    p_ask = call("/ask", {"text": "switch layout please"})
    esc1 = len(evs("escalate_big"))
    ok_e = (overlap
            and g_ask["route"] == "george" and esc1 == esc0 + 1
            and s_ask["route"] == "index" and all(o["kind"] == "index" for o in s_ask["options"])
            and t_ask["options"] and t_ask["options"][0]["kind"] == "smart_app"
            and p_ask["options"] and p_ask["options"][0]["kind"] == "smart_app")
    grade("e-parallel-lane+grammar", ok_e,
          f"web leg done ts={web_done['ts']:.2f} inside big job window [{bj['ts']:.2f},{be['ts']:.2f}] overlap={overlap}; "
          f"'George ...' route={g_ask['route']} escalations {esc0}->{esc1} (only on specifier); "
          f"'system ...' route={s_ask['route']} options all index={all(o['kind']=='index' for o in s_ask['options'])}; "
          f"smart apps lead for action asks: time->{t_ask['options'][0]['kind'] if t_ask['options'] else None}, "
          f"layout->{p_ask['options'][0]['kind'] if p_ask['options'] else None}")

    # residents survived everything
    grade("residents-untouched",
          tier_pid("sense-ear") == resident_pid0 and signals_of("sense-ear") == []
          and tier_pid("frigate-mock") == frigate_pid0 and signals_of("frigate-mock") == [],
          f"sense-ear pid {resident_pid0} stable, signals={signals_of('sense-ear')}; "
          f"frigate-mock pid {frigate_pid0} stable, signals={signals_of('frigate-mock')}")

finally:
    try:
        summary = {"all_pass": all(r["pass"] for r in RESULTS), "results": RESULTS}
        json.dump(summary, open(os.path.join(WORK, "grade-summary.json"), "w"), indent=1)
        print("GRADE-SUMMARY", json.dumps({r["property"]: r["pass"] for r in RESULTS}))
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except Exception: proc.kill()
        # the mocks are setsid: they outlive the router unless reaped.
        reap_orphans()
