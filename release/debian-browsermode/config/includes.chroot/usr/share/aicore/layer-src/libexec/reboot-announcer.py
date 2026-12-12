#!/usr/bin/env python3
"""reboot-announcer.py — announce a scheduled kernel reboot
2 hours ahead (D-3, 2026-12-11).

PLAIN: when a kernel update has landed and is waiting on a
reboot (kernel-update-state.json names a pending kernel),
the reboot will happen at this machine's update window
(update-window.json). Two hours before that window, this
announcer fires ONCE per pending kernel:

  - a delta in deltas/reboot.jsonl (the tiers read the
    delta stream — the announcement rides it),
  - reboot-announce.json in the state dir (the dashboard's
    Setup surface shows it — the chat-visible record),
  - a desktop toast via notify-send to every graphical
    session on the machine, when one exists (the toast
    rides the session's own notification daemon),
  - and the floor's `reboot` answer reports the same state
    to anyone who asks in chat.

Run by aicore-reboot-care.timer every 15 minutes; the
service first re-renders the apt window config
(update-window.py render), so an owner window change lands
without root. State dir: AICORE_STATE env override (tests),
default /var/lib/aicore. Stdlib only.
"""
import glob
import json
import os
import pwd
import subprocess
import sys
import time

STATE = os.environ.get("AICORE_STATE", "/var/lib/aicore")
WINDOW = os.path.join(STATE, "update-window.json")
KSTATE = os.path.join(STATE, "kernel-update-state.json")
ANNOUNCE = os.path.join(STATE, "reboot-announce.json")
DELTAS = os.path.join(STATE, "deltas")
LEAD_S = 2 * 3600


def load(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def next_window_epoch(window, now=None):
    now = now or time.time()
    lt = time.localtime(now)
    hh, mm = (int(x) for x in window.split(":"))
    cand = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday,
                        hh, mm, 0, 0, 0, -1))
    if cand <= now:
        cand += 86400
    return cand


def toast(title, body):
    """notify-send into every graphical session. Returns a
    list of per-session outcomes (strings) — the receipt of
    what the toast leg actually did, never an assumption."""
    outcomes = []
    for bus in sorted(glob.glob("/run/user/*/bus")):
        uid = int(bus.split("/")[3])
        try:
            user = pwd.getpwuid(uid).pw_name
        except Exception:
            continue
        env = {"DISPLAY": ":0",
               "DBUS_SESSION_BUS_ADDRESS": f"unix:path={bus}",
               "XDG_RUNTIME_DIR": f"/run/user/{uid}"}
        cmd = ["notify-send", "-u", "critical", "-a", "AI Core",
               title, body]
        try:
            if os.getuid() == 0 and uid != 0:
                r = subprocess.run(
                    ["runuser", "-u", user, "--", "env"] +
                    [f"{k}={v}" for k, v in env.items()] + cmd,
                    capture_output=True, text=True, timeout=15)
            elif os.getuid() == uid:
                r = subprocess.run(cmd, env={**os.environ, **env},
                                   capture_output=True, text=True,
                                   timeout=15)
            else:
                outcomes.append(f"{user}: skipped (not our "
                                f"session, not root)")
                continue
            outcomes.append(
                f"{user}: rc={r.returncode} "
                f"{(r.stderr or '').strip()[:100]}")
        except Exception as e:
            outcomes.append(f"{user}: {type(e).__name__}: {e}")
    if not outcomes:
        outcomes.append("no graphical session found "
                        "(no /run/user/*/bus) — toast not sent")
    return outcomes


def delta(rec):
    os.makedirs(DELTAS, exist_ok=True)
    p = os.path.join(DELTAS, "reboot.jsonl")
    with open(p, "a") as f:
        f.write(json.dumps(rec) + "\n")
    try:
        os.chmod(p, 0o664)
    except Exception:
        pass


def main():
    win = (load(WINDOW) or {}).get("window", "03:30")
    ks = load(KSTATE) or {}
    pending = ks.get("pending_kernel")
    prev = load(ANNOUNCE) or {}
    now = time.time()
    if not pending:
        if prev.get("state") == "announced":
            rec = {"state": "cleared",
                   "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                   "note": "the pending kernel is now running "
                           "(or gone) — announcement cleared"}
            with open(ANNOUNCE, "w") as f:
                json.dump(rec, f, indent=1)
            print("REBOOT_ANNOUNCE cleared (no pending kernel)")
        else:
            print("REBOOT_ANNOUNCE idle (no pending kernel)")
        return 0
    nxt = next_window_epoch(win, now)
    when = time.strftime("%Y-%m-%d %H:%M %Z",
                         time.localtime(nxt))
    lead = nxt - now
    if lead > LEAD_S:
        print(f"REBOOT_ANNOUNCE pending={pending} window={win} "
              f"next={when} lead={int(lead)}s (>2h, waiting)")
        return 0
    key = f"{pending}@{time.strftime('%Y-%m-%d', time.localtime(nxt))}T{win}"
    if prev.get("key") == key and prev.get("state") == "announced":
        print(f"REBOOT_ANNOUNCE already announced: {key}")
        return 0
    title = "AI Core: reboot scheduled"
    body = (f"A kernel update ({pending}) is installed and "
            f"waiting. This machine will reboot at {when} "
            f"(your update window, {win}) to start running it. "
            f"Save your work before then.")
    outcomes = toast(title, body)
    rec = {"state": "announced", "key": key,
           "pending_kernel": pending, "window": win,
           "reboot_at": time.strftime("%Y-%m-%dT%H:%M:%S%z",
                                      time.localtime(nxt)),
           "announced_ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "channels": {"delta": "deltas/reboot.jsonl",
                        "dashboard": "reboot-announce.json "
                                     "(Setup surface)",
                        "chat": "floor answer: reboot",
                        "toast": outcomes}}
    with open(ANNOUNCE, "w") as f:
        json.dump(rec, f, indent=1)
    try:
        os.chmod(ANNOUNCE, 0o664)
    except Exception:
        pass
    d = dict(rec)
    d["kind"] = "reboot-announce"
    d["source"] = "aicore-reboot-announcer"
    d["note"] = body
    delta(d)
    print(f"REBOOT_ANNOUNCE fired: {key} toast={outcomes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
