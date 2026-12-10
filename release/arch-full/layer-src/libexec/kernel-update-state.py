#!/usr/bin/env python3
"""kernel-update-state.py — kernel auto-update STATE EXPORT (Arch track).

Same contract as the Debian track's exporter: ACORE's Updates view
reads /var/lib/aicore/kernel-update-state.json and displays it; it
never drives updates. This exporter is the only writer. Arch sources:
  enabled        aicore-autoupdate.timer is enabled (the greeter/
                 installer-configured pacman auto-update door)
  last_check     mtime of the newest autoupdate log sync, else the
                 pacman sync-db dir mtime
  last_applied   timestamp of the last completed pacman transaction
                 in /var/log/pacman.log, else null
  pending_kernel installed linux package version != running kernel
                 release (a reboot is owed), else null
  errors         recent error lines from the autoupdate log
Stdlib only, read-only apart from the export file itself.
"""
import glob, json, os, subprocess, time

OUT = "/var/lib/aicore/kernel-update-state.json"
AUTOLOG = "/var/log/aicore-autoupdate.log"


def iso(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(ts)) if ts else None


def timer_enabled():
    try:
        r = subprocess.run(["systemctl", "is-enabled",
                            "aicore-autoupdate.timer"],
                           capture_output=True, text=True, timeout=10)
        if r.stdout.strip() == "enabled":
            return True
    except Exception:
        pass
    return os.path.exists(
        "/etc/systemd/system/timers.target.wants/aicore-autoupdate.timer")


def last_applied():
    try:
        last = None
        for ln in open("/var/log/pacman.log", errors="replace"):
            if "transaction completed" in ln and ln.startswith("["):
                last = ln[1:ln.index("]")]
        return last
    except Exception:
        return None


def main():
    state = {"enabled": False, "last_check": None, "last_applied": None,
             "pending_kernel": None, "errors": [],
             "exported": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
             "mechanism": "aicore-autoupdate.timer -> pacman -Syu "
                          "(background, no auto-reboot)"}
    state["enabled"] = timer_enabled()
    if os.path.exists(AUTOLOG):
        state["last_check"] = iso(os.path.getmtime(AUTOLOG))
        try:
            for ln in open(AUTOLOG, errors="replace").read().splitlines():
                low = ln.lower()
                if "error" in low or "failed" in low:
                    state["errors"].append(ln[:200])
            state["errors"] = state["errors"][-5:]
        except Exception:
            pass
    elif os.path.isdir("/var/lib/pacman/sync"):
        state["last_check"] = iso(os.path.getmtime("/var/lib/pacman/sync"))
    state["last_applied"] = last_applied()
    try:
        running = os.uname().release
        state["running_kernel"] = running
        r = subprocess.run(["pacman", "-Q", "linux"], capture_output=True,
                           text=True, timeout=10)
        if r.returncode == 0:
            ver = r.stdout.split()[-1]              # e.g. 6.18.3.arch1-1
            norm = ver.replace(".arch", "-arch")    # -> 6.18.3-arch1-1
            state["pending_kernel"] = ver if norm != running else None
    except Exception as e:
        state["errors"].append(f"kernel scan: {e}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(state, f, indent=1)
    print(f"KERNEL_UPDATE_STATE enabled={state['enabled']} "
          f"pending={state['pending_kernel']} -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
