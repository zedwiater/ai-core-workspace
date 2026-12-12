#!/usr/bin/env python3
"""tab_vms.py — the VMs tab, IN-IMAGE build (browsermode4).

PLAIN: on a reference install this tab lists the libvirt guests via the
house's vm_helper. This machine runs no guest fleet — it IS a node,
not the host. The tab says exactly that, and points at the one
microVM story this machine does have: the Docker Sandboxes agent
separation, whose setup is the user's own step (the launcher in
the menu presents it). If sbx is ever installed here, its sandboxes
are listed from `sbx list` — real output or nothing.

Usage: tab_vms.py [--dump]   (default: redraw every 60 s)
"""
import os, shutil, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

REFRESH = 60


def render():
    f = common.host_facts()
    out = [f"VMs & MICROVMS — on this machine ({f['host']})", ""]
    out.append("This machine hosts no libvirt guest fleet — the "
               "guest registry lives on a reference install, and this tab "
               "will not borrow its list.")
    out.append("")
    sbx = shutil.which("sbx")
    if sbx:
        try:
            r = subprocess.run([sbx, "list"], capture_output=True,
                               text=True, timeout=20)
            out.append("Docker Sandboxes on this machine "
                       "(`sbx list`):")
            out.append((r.stdout or r.stderr or "(no output)")
                       .strip()[:1200])
        except Exception as e:
            out.append(f"sbx is installed but did not answer: {e}")
    else:
        out.append("Docker Sandboxes (the agent microVM) is not "
                   "installed on this machine yet. Setting it up is "
                   "your step by design — the launcher explains and "
                   "asks first:")
        out.append("  menu -> AI Core -> Set up the agent microVM")
        out.append("  or in a terminal:  aicore-microvm-setup")
        out.append("The sign-in is your own Docker account; nothing "
                   "installs or signs in silently.")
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
