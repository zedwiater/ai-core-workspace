#!/bin/sh
# reboot-window — fire at the owner-chosen reboot window
# (installer-set; Zak's kernel-reboot design, 2026-12-11).
# Reboots ONLY when a kernel update is actually pending; the
# window is a standing permission for an owed reboot, never a
# nightly reboot for its own sake.
set -u
/usr/bin/python3 /usr/libexec/aicore/kernel-update-state.py >/dev/null 2>&1 || true
if grep -q '"pending_kernel": "' /var/lib/aicore/kernel-update-state.json 2>/dev/null; then
  echo "reboot-window: pending kernel — rebooting inside the owner window"
  systemctl reboot
else
  echo "reboot-window: no pending kernel — no reboot"
fi
exit 0
