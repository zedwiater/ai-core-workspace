#!/usr/bin/env python3
"""greeter.py — AI Core CLI first-run greeter (spec §1 Layer 2).

PLAIN: when AI Core CLI starts on a machine, the greeter runs the
census (what can this hardware actually do?), the strange-system
survey (what is already here?), builds the guidance-corpus index,
forms the tiers, and writes the expectation table where the user —
and the floor — can read it. It promises only what the census
measured: on a box with no GPU and no models, the honest tier is
the script floor, and the table says so.

Usage: greeter.py [--state DIR]   (default $AI_CORE_CLI_STATE or
       <prefix>/state). Exit 0 only if census + index both landed.
"""
import json, os, subprocess, sys, time

PREFIX = os.environ.get("AI_CORE_CLI_PREFIX", "/opt/ai-core-cli")
STATE = os.environ.get("AI_CORE_CLI_STATE", os.path.join(PREFIX, "state"))
if "--state" in sys.argv:
    STATE = sys.argv[sys.argv.index("--state") + 1]
CORE = os.path.join(PREFIX, "core")
CLI = os.path.join(PREFIX, "cli")
CORPUS = os.path.join(PREFIX, "corpus")

def run(cmd):
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    return r, round((time.time() - t0) * 1000)

def main():
    os.makedirs(STATE, exist_ok=True)
    steps = {}
    r, ms = run([sys.executable, os.path.join(CORE, "census.py"), "--out", STATE])
    steps["census"] = {"rc": r.returncode, "ms": ms}
    r2, ms2 = run([sys.executable, os.path.join(CORE, "survey.py"), "--out", STATE])
    steps["survey"] = {"rc": r2.returncode, "ms": ms2}
    sys.path.insert(0, CLI)
    import cli_index
    d = cli_index.build(CORPUS, os.path.join(STATE, "index.json"))
    steps["index"] = {"chunks": d["chunks"], "kind": d["kind"]}
    exp = json.load(open(os.path.join(STATE, "expectations.json")))
    tiers = exp["expectations"]["tiers"]
    conv = [t for t in tiers if t["tier"] == "conversation"][0]
    formed = "script floor" if conv["status"] == "unavailable" else conv["status"]
    greet = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "host": os.uname().nodename,
             "tier_formed": formed, "steps": steps,
             "threshold_note": "Spec S3 numbers are PROPOSED (Zak's red pen), not ratified."}
    with open(os.path.join(STATE, "greeter.json"), "w") as f:
        json.dump(greet, f, indent=1)
    print(f"AI Core CLI greeter — host {greet['host']}")
    print(f"Tier formed: {formed}")
    print(open(os.path.join(STATE, "expectations.md")).read())
    ok = steps["census"]["rc"] == 0 and d["chunks"] > 0
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
