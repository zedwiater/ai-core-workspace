#!/bin/sh
# autoupdate.sh — the Arch-track kernel/package auto-update door.
# Configured at the greeter/installer (owner's ruling, 2026-12-09):
# kernel auto-updates run in the background via the package manager;
# this is the Arch equivalent of the Debian track's unattended-
# upgrades shape. Full -Syu only (never a partial upgrade — partial
# upgrades are the unsupported Arch failure mode), no auto-reboot:
# a pending kernel is reported through the state export instead.
# Every run appends to /var/log/aicore-autoupdate.log and refreshes
# /var/lib/aicore/kernel-update-state.json (ACORE displays, never
# drives).
set -u
LOG=/var/log/aicore-autoupdate.log
mkdir -p /var/log /var/lib/aicore
echo "=== autoupdate $(date -Is)" >> "$LOG"
if pacman -Syu --noconfirm >> "$LOG" 2>&1; then
  echo "RESULT ok $(date -Is)" >> "$LOG"
else
  echo "RESULT failed rc=$? $(date -Is)" >> "$LOG"
fi
/usr/bin/python3 /usr/libexec/aicore/kernel-update-state.py >> "$LOG" 2>&1 || true
exit 0
