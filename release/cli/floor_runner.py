#!/usr/bin/env python3
"""floor_runner.py — AI Core CLI script floor (deterministic, no model).

PLAIN: the never-zero layer of the CLI distro. It answers the
predictable asks with scripts, not weights: look something up in the
guidance-corpus index, read back the census expectation table, read
back the strange-system survey, report system status, tell the time,
and (network permitting, labeled as such) run the free-tier web
search. Anything outside that map gets an honest soft fail — a plain
statement that the floor cannot do it and no seat is installed —
never an invented answer.

WHY THIS FILE EXISTS (stated plainly): the repo at 402254b has no
router/floor runner module. source/core/floor.py is the theme +
wake/dwell alignment-monitor module, and source/core/quick_actions.py
is a headless engine for GUI buttons. This runner is the minimal
honest floor built for the CLI segment from the repo's real pieces:
census.py, survey.py, websearch.py, and cli_index.py (the lexical
adaptation of the dashboard semantic index pattern).

Usage: floor_runner.py <ask...>
  index <query...>     search the guidance-corpus index
  census               expectation-table summary from the last census
  survey               findings summary from the last survey
  status               host / service / tier status
  time                 local time
  websearch <query...> DuckDuckGo lite search (NETWORK — labeled)
  <anything else>      routed by keyword; unmatched = honest soft fail
Env: AI_CORE_CLI_PREFIX (default /opt/ai-core-cli), AI_CORE_CLI_STATE.
"""
import json, os, subprocess, sys, time

PREFIX = os.environ.get("AI_CORE_CLI_PREFIX", "/opt/ai-core-cli")
STATE = os.environ.get("AI_CORE_CLI_STATE", os.path.join(PREFIX, "state"))
CLI = os.path.join(PREFIX, "cli")
CORE = os.path.join(PREFIX, "core")

def _load(name):
    try:
        return json.load(open(os.path.join(STATE, name)))
    except Exception:
        return None

def do_index(q):
    sys.path.insert(0, CLI)
    import cli_index
    idx = os.path.join(STATE, "index.json")
    if not os.path.exists(idx):
        return {"ok": False, "soft_fail": "index not built yet — run the greeter first"}
    r = cli_index.search(idx, q, 5)
    return {"ok": bool(r["hits"]), "kind": r["kind"], "hits": r["hits"]}

def do_census():
    e = _load("expectations.json")
    if not e:
        return {"ok": False, "soft_fail": "no census on file — run the greeter first"}
    return {"ok": True, "budget": e["expectations"]["budget"],
            "tiers": [{"tier": t["tier"], "status": t["status"],
                       "expectation": t.get("expectation", t.get("announcement", ""))}
                      for t in e["expectations"]["tiers"]]}

def do_survey():
    s = _load("survey.json")
    if not s:
        return {"ok": False, "soft_fail": "no survey on file — run the greeter first"}
    return {"ok": True, "keys": sorted(s.keys()),
            "suggestions": len(s.get("suggestions", [])),
            "cards": len(s.get("cards", s.get("registry_cards", [])))}

def do_status():
    e = _load("expectations.json")
    tier = "script floor"
    if e:
        conv = [t for t in e["expectations"]["tiers"] if t["tier"] == "conversation"]
        if conv and conv[0]["status"] != "unavailable":
            tier = conv[0]["status"]
    out = {"ok": True, "host": os.uname().nodename, "tier": tier,
           "floor": "up", "seat": "none installed" if tier == "script floor" else tier}
    r = _load("reality.json")
    if r:
        # Reality-refresh (Zak, 2026-12-03): when a reality
        # record exists (compiled by libexec/reality.py on the
        # aicore-reality timer), the seat line DERIVES from it
        # -- never from language written at install time. On
        # floor hardware the record honestly reads: no seats,
        # script floor.
        out["seat"] = r["derived"]["seat_line"]
        out["mode"] = r["mode"]
        out["reality_as_of"] = r["compiled_at"]
    return out

def do_websearch(q):
    t0 = time.time()
    try:
        out = subprocess.run([sys.executable, os.path.join(CORE, "websearch.py"), q],
                             capture_output=True, text=True, timeout=30)
        return {"ok": out.returncode == 0, "network": True,
                "elapsed_ms": round((time.time() - t0) * 1000),
                "output": out.stdout.strip()[:1200], "stderr": out.stderr.strip()[:200]}
    except Exception as ex:
        return {"ok": False, "network": True, "soft_fail": f"websearch failed: {ex}"}

def route(text):
    t = text.strip()
    low = t.lower()
    if low.startswith("index ") or low.startswith("search corpus"):
        return do_index(t.split(" ", 1)[1] if " " in t else "")
    if "census" in low or "expectation" in low or "tier" in low:
        return do_census()
    if "survey" in low:
        return do_survey()
    if "status" in low or "health" in low:
        return do_status()
    if low.startswith("websearch ") or low.startswith("web "):
        return do_websearch(t.split(" ", 1)[1])
    if "time" in low or "clock" in low:
        return {"ok": True, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    return {"ok": False, "soft_fail": ("outside the script floor's map: no seat is "
            "installed on this tier, so this ask is deferred honestly rather "
            "than answered by invention"), "ask": t}

if __name__ == "__main__":
    ask = " ".join(sys.argv[1:])
    if not ask:
        print(__doc__); sys.exit(2)
    print(json.dumps(route(ask), indent=1))
