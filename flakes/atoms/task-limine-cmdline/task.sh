#!/usr/bin/env bash
set -euo pipefail
PARAM="${1:?usage: task-limine-cmdline <kernel-param> [target-root]}"
ROOT="${2:-/}"
DEF="$ROOT/etc/default/limine"
CONF="$ROOT/boot/limine.conf"
[ -f "$DEF" ] || { echo "RECEIPT FAIL: $DEF not found"; exit 1; }
if grep -q -- "$PARAM" "$DEF"; then
  echo "already present in $DEF (no change)"
else
  printf 'KERNEL_CMDLINE[default]+=" %s"\n' "$PARAM" >> "$DEF"
  echo "appended to $DEF: KERNEL_CMDLINE[default]+=\" $PARAM\""
fi
if [ "${TARGET_ROOT:-}" != "" ] || [ "$ROOT" != "/" ]; then
  echo "rig mode: limine-mkinitcpio stubbed by the harness PATH"
fi
limine-mkinitcpio
if grep -q -- "$PARAM" "$CONF"; then
  echo "VERIFIED in $CONF: $PARAM"
  echo "RECEIPT OK task-limine-cmdline param=$PARAM root=$ROOT (takes effect next boot; /proc/cmdline confirms after reboot)"
else
  echo "RECEIPT FAIL: $PARAM not in $CONF after limine-mkinitcpio"; exit 1
fi
