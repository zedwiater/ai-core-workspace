#!/usr/bin/env python3
"""kernel-update-state.py — kernel auto-update STATE EXPORT (browsermode3).

ACORE's Updates view reads /var/lib/aicore/kernel-update-state.json
and displays it; it never drives updates. This exporter is the only
writer. It reads apt / unattended-upgrades state and reports:
  enabled       unattended-upgrades present + periodic updates on
  last_check    mtime of the apt periodic update-success stamp
  last_applied  mtime of the newest unattended-upgrades log entry dir
  pending_kernel  newest installed linux-image version != running
                  kernel release, else null
  errors        tail lines mentioning errors from the u-u log, if any
Stdlib only, read-only apart from the export file itself.
"""
import glob, json, os, subprocess, time

OUT = "/var/lib/aicore/kernel-update-state.json"


def iso(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(ts)) if ts else None


def main():
    state = {"enabled": False, "last_check": None, "last_applied": None,
             "pending_kernel": None, "errors": [],
             "exported": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    try:
        r = subprocess.run(["apt-config", "dump"], capture_output=True,
                           text=True, timeout=15)
        state["enabled"] = 'APT::Periodic::Unattended-Upgrade "1"' in r.stdout \
            and os.path.exists("/usr/bin/unattended-upgrade")
    except Exception as e:
        state["errors"].append(f"apt-config: {e}")
    stamp = "/var/lib/apt/periodic/update-success-stamp"
    if os.path.exists(stamp):
        state["last_check"] = iso(os.path.getmtime(stamp))
    logs = sorted(glob.glob("/var/log/unattended-upgrades/*.log"))
    if logs:
        state["last_applied"] = iso(os.path.getmtime(logs[-1]))
        try:
            for ln in open(logs[-1], errors="replace").read().splitlines():
                if "ERROR" in ln or "error" in ln.lower() and "no error" not in ln.lower():
                    state["errors"].append(ln[:200])
            state["errors"] = state["errors"][-5:]
        except Exception:
            pass
    try:
        running = os.uname().release
        vers = []
        for v in glob.glob("/boot/vmlinuz-*"):
            vers.append(os.path.basename(v).replace("vmlinuz-", ""))
        newer = [v for v in sorted(vers) if v != running]
        state["pending_kernel"] = newer[-1] if newer else None
        state["running_kernel"] = running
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
