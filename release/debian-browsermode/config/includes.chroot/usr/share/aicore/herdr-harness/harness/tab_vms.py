#!/usr/bin/env python3
"""tab_vms.py — the VMs tab, PC view (spec S9.2).

PLAIN: this PC's guest registry as vm_helper reports it — every
guest, its class, its size, and whether it is running. The tab asks
vm_helper (the house tool that owns the registry) and prints its
answer; if vm_helper cannot answer, the tab says so rather than
remembering yesterday's list. Read-only: this tab never starts,
stops, or erases a guest.

Usage: tab_vms.py [--dump]   (default: redraw every 60 s)
"""
import json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 60
VM_HELPER = "/usr/local/bin/vm-helper (not part of a standalone node — this pane degrades honestly)"


def vm_list():
    try:
        r = subprocess.run([sys.executable, VM_HELPER, "list"],
                           capture_output=True, text=True, timeout=30)
        d = json.loads(r.stdout)
        return d.get("vms", []), d.get("ts")
    except Exception:
        return None, None


def render():
    f = common.host_facts()
    out = [f"VMs - guests on this PC ({f['host']}), per vm_helper", ""]
    vms, ts = vm_list()
    if vms is None:
        out.append("vm_helper did not answer just now - the guest list "
                   "is not shown from memory; it will be asked again.")
        return "\n".join(out)
    out.append(f"vm_helper answered at: {ts or '?'} - {len(vms)} guests")
    out.append("")
    out.append(f"{'Guest':<12}{'Class':<12}{'vCPU':>5}{'RAM':>9}"
               f"{'Disk':>7}  State")
    for v in vms:
        ram = v.get("ram_mib")
        ram_s = f"{round(ram / 1024, 1)} GiB" if ram else "?"
        out.append(f"{v.get('name', '?'):<12}{v.get('class', '?'):<12}"
                   f"{v.get('vcpu', '?'):>5}{ram_s:>9}"
                   f"{str(v.get('disk_gb', '?')) + ' G':>7}  "
                   f"{v.get('state', '?')}")
    running = sum(1 for v in vms if v.get("state") == "running")
    out.append("")
    out.append(f"Running: {running} of {len(vms)}. Guest work (boots, "
               f"installs, tests) happens through vm_helper and the "
               f"build records - this tab only reports.")
    return "\n".join(out)


def main():
    if "--dump" in sys.argv:
        print(render())
        return 0
    while True:
        try:
            print("\033[2J\033[H" + render(), flush=True)
            time.sleep(REFRESH)
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    sys.exit(main())
