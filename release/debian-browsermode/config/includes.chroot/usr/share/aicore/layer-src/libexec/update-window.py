#!/usr/bin/env python3
"""update-window.py — the kernel-reboot window (D-3, 2026-12-11).

PLAIN: kernel + security updates install themselves in the
background (the owner's Dec-9 ruling). When a new kernel
lands, the machine must reboot to run it — and a reboot is
never a surprise. At install, the greeter records this
machine's reboot WINDOW (default 03:30 local; the owner's
choice, changeable); this tool renders the window into the
unattended-upgrades configuration, and the reboot announcer
(aicore-reboot-care.timer) warns 2 hours ahead through the
delta stream, the dashboard, a desktop toast, and the
floor's `reboot` answer.

Commands:
  ensure      create the default record if none exists;
              render the apt config (rendering needs root)
  show        print the record + the rendered apt values
  set HH:MM   record the owner's window (source=owner) and
              ledger the change; renders immediately when
              run as root, otherwise the reboot-care timer
              renders within 15 minutes
  render      re-render the apt config from the record

State: /var/lib/aicore/update-window.json (the AICORE_STATE
env var overrides the state dir, for tests). The rendered
file is /etc/apt/apt.conf.d/52aicore-reboot-window
(AICORE_APT_CONF overrides the path, for tests). Stdlib only.
"""
import json
import os
import re
import sys
import time

STATE = os.environ.get("AICORE_STATE", "/var/lib/aicore")
RECORD = os.path.join(STATE, "update-window.json")
APT_CONF = os.environ.get(
    "AICORE_APT_CONF", "/etc/apt/apt.conf.d/52aicore-reboot-window")
LEDGER = os.path.join(STATE, "changes.jsonl")
DEFAULT_WINDOW = "03:30"


def load():
    try:
        with open(RECORD) as f:
            d = json.load(f)
        if isinstance(d, dict) and valid(d.get("window", "")):
            return d
    except Exception:
        pass
    return None


def valid(w):
    return bool(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", w or ""))


def save(rec):
    os.makedirs(STATE, exist_ok=True)
    with open(RECORD, "w") as f:
        json.dump(rec, f, indent=1)
    try:
        os.chmod(RECORD, 0o664)
    except Exception:
        pass


def ledger(summary):
    rec = {"id": "c" + time.strftime("%Y%m%d%H%M%S"),
           "action": "aicore-update-window",
           "target": RECORD,
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "summary": summary, "status": "applied",
           "reverted": False, "before_ref": {}, "after_ref": {},
           "can_revert": False,
           "helper_note": "rendered by update-window.py into "
                          + APT_CONF}
    try:
        with open(LEDGER, "a") as f:
            f.write(json.dumps(rec) + "\n")
        os.chmod(LEDGER, 0o664)
    except Exception:
        pass


def render(rec):
    """Write the unattended-upgrades reboot config. Root only;
    returns (ok, note)."""
    body = (
        "// AI Core reboot window — RENDERED by update-window.py\n"
        "// from /var/lib/aicore/update-window.json (the owner's\n"
        "// chosen window). Do not edit by hand: change the\n"
        "// window with `aicore-update-window set HH:MM` (the\n"
        "// dashboard's Setup surface shows it); this file is\n"
        "// re-rendered by the greeter and the reboot-care\n"
        "// timer. A kernel update reboots the machine ONLY at\n"
        "// this window, and the announcer warns 2 hours ahead.\n"
        "Unattended-Upgrade::Automatic-Reboot \"true\";\n"
        f"Unattended-Upgrade::Automatic-Reboot-Time \"{rec['window']}\";\n")
    try:
        os.makedirs(os.path.dirname(APT_CONF), exist_ok=True)
        with open(APT_CONF, "w") as f:
            f.write(body)
        return True, f"rendered {APT_CONF} (window {rec['window']})"
    except PermissionError:
        return False, ("not root — the record is saved and the "
                       "reboot-care timer renders it within "
                       "15 minutes (or run: sudo "
                       "aicore-update-window render)")


def ensure():
    rec = load()
    if rec is None:
        rec = {"window": DEFAULT_WINDOW, "source": "default",
               "set_ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "note": "Default window recorded by the greeter "
                       "at install. It is the owner's to change "
                       "(aicore-update-window set HH:MM); until "
                       "changed, a kernel reboot happens only "
                       "at this time and is announced 2 hours "
                       "ahead."}
        save(rec)
        ledger(f"update window recorded: {DEFAULT_WINDOW} "
               f"(default at install)")
        print(f"UPDATE_WINDOW default recorded: {DEFAULT_WINDOW}")
    ok, note = render(rec)
    print(f"UPDATE_WINDOW {rec['window']} source={rec['source']} "
          f"render: {note}")
    return 0


def show():
    rec = load()
    if rec is None:
        print("UPDATE_WINDOW none recorded yet (the greeter "
              "records the default at install)")
        return 1
    print(json.dumps(rec, indent=1))
    try:
        with open(APT_CONF) as f:
            print(f.read())
    except Exception as e:
        print(f"rendered apt config unreadable: {e}")
    return 0


def set_window(w):
    if not valid(w):
        print(f"bad window {w!r} — use HH:MM, 00:00-23:59")
        return 2
    old = load()
    rec = {"window": w, "source": "owner",
           "set_ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "note": "Owner-chosen reboot window. Kernel updates "
                   "reboot only at this time, announced 2 "
                   "hours ahead."}
    save(rec)
    ledger(f"update window: "
           f"{old['window'] if old else '(none)'} -> {w} (owner)")
    ok, note = render(rec)
    print(f"UPDATE_WINDOW set {w} (owner) — {note}")
    return 0


def main():
    args = sys.argv[1:]
    if not args or args[0] == "show":
        return show()
    if args[0] == "ensure":
        return ensure()
    if args[0] == "render":
        rec = load()
        if rec is None:
            return ensure()
        ok, note = render(rec)
        print(f"UPDATE_WINDOW render: {note}")
        return 0 if ok else 1
    if args[0] == "set" and len(args) == 2:
        return set_window(args[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
