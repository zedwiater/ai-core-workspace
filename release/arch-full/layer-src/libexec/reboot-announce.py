#!/usr/bin/env python3
"""reboot-announce — the reboot announcer (Zak's kernel-reboot
design, 2026-12-11).

PLAIN: kernel updates land in the background; when one leaves a
reboot owed, the reboot happens inside the window the owner
chose at install — never as a surprise. Two hours before that
window this script announces the coming reboot through every
surface the node has: a delta record (the tiers read the delta
stream), a notification record the dashboard/chat surfaces read,
and a desktop toast where a graphical session exists. Each leg
reports whether it actually fired; nothing is claimed that did
not happen.

PRECISE: run by aicore-reboot-announce.timer, whose OnCalendar
the installer sets to (reboot window - ANNOUNCE_LEAD_HOURS) via
a drop-in. State: /etc/aicore/update-window.conf (REBOOT_WINDOW
HH:MM, ANNOUNCE_LEAD_HOURS), /var/lib/aicore/kernel-update-
state.json (pending_kernel). Announces only when a kernel is
pending and now is inside the lead window before the next
scheduled reboot; --force announces regardless (owner test).
Stdlib only.
"""
import json, os, subprocess, sys, time
from datetime import datetime, timedelta

CONF = "/etc/aicore/update-window.conf"
KSTATE = "/var/lib/aicore/kernel-update-state.json"
STATE = "/var/lib/aicore"
DELTA = os.path.join(STATE, "deltas", "system.jsonl")
NOTIF_DIR = os.path.join(STATE, "notifications")
NOTIF = os.path.join(NOTIF_DIR, "reboot-pending.json")


def conf():
    out = {"REBOOT_WINDOW": "03:30", "ANNOUNCE_LEAD_HOURS": "2"}
    try:
        for line in open(CONF):
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                out[k.strip()] = v.strip()
    except OSError:
        pass
    return out


def next_reboot(now, hhmm):
    h, m = (int(x) for x in hhmm.split(":"))
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t > now else t + timedelta(days=1)


def toast(msg):
    """Best-effort desktop toast via the owner's session bus."""
    bus = "/run/user/1000/bus"
    if not os.path.exists(bus):
        return "no-session-bus"
    try:
        # NB: the bus address must be set AFTER sudo (its env_reset
        # strips ours): sudo -> env -> notify-send, as the owner.
        r = subprocess.run(
            ["sudo", "-u", "aicore", "env",
             "DBUS_SESSION_BUS_ADDRESS=unix:path=" + bus,
             "DISPLAY=:0", "notify-send", "-u", "critical",
             "AI Core", msg], capture_output=True, text=True,
            timeout=15)
        return "sent" if r.returncode == 0 else \
            "failed:%s" % (r.stderr or "")[-80:]
    except Exception as e:
        return "failed:%s" % str(e)[:80]


def main():
    force = "--force" in sys.argv
    cfg = conf()
    lead = int(cfg.get("ANNOUNCE_LEAD_HOURS", "2"))
    try:
        ks = json.load(open(KSTATE))
    except Exception:
        ks = {}
    pending = ks.get("pending_kernel")
    now = datetime.now().astimezone()
    nxt = next_reboot(now, cfg["REBOOT_WINDOW"])
    in_window = now >= (nxt - timedelta(hours=lead))
    if not pending and not force:
        print("ANNOUNCE_SKIP no pending kernel")
        return 0
    if not in_window and not force:
        print("ANNOUNCE_SKIP outside lead window (next %s)"
              % nxt.isoformat())
        return 0
    msg = ("Kernel update is installed. This machine will reboot "
           "at %s (your chosen window) to start using it."
           % nxt.strftime("%H:%M"))
    rec = {"ts": now.isoformat(), "kind": "reboot-announce",
           "pending_kernel": pending, "reboot_at": nxt.isoformat(),
           "window": cfg["REBOOT_WINDOW"], "lead_hours": lead,
           "forced": force}
    legs = {}
    try:
        os.makedirs(os.path.dirname(DELTA), exist_ok=True)
        with open(DELTA, "a") as f:
            f.write(json.dumps(rec) + "\n")
        legs["delta"] = "written"
    except Exception as e:
        legs["delta"] = "failed:%s" % str(e)[:80]
    try:
        os.makedirs(NOTIF_DIR, exist_ok=True)
        with open(NOTIF, "w") as f:
            json.dump(dict(rec, message=msg), f, indent=1)
        legs["notification_record"] = "written"
    except Exception as e:
        legs["notification_record"] = "failed:%s" % str(e)[:80]
    legs["toast"] = toast(msg)
    rec["legs"] = legs
    print("ANNOUNCE_OK " + json.dumps(legs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
