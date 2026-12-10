#!/bin/sh
# aicore-autologin-setup — installed first screen (browsermode5,
# BM4 fix item 4) + the desktop user's group seat (item 3).
#
# PLAIN: the live session autologins to the dashboard, but an
# INSTALLED system landed on the stock Debian login screen —
# the shipped lightdm drop-in names the live user ("user"), who
# does not exist on an installed box. This oneshot runs as root
# BEFORE the display manager on every boot and, on installed
# systems only, points autologin at the machine's real first
# user. It also seats that user in the aicore group, which is
# what makes /var/lib/aicore (group aicore, group-writable)
# adjustable by the person the adjustment tools exist for —
# before their first session starts, not after a re-login.
set -u
# Live boots keep the shipped live posture untouched.
if grep -q "boot=live" /proc/cmdline 2>/dev/null; then
  exit 0
fi
U=$(awk -F: '$3 >= 1000 && $3 < 60000 {print $1; exit}' /etc/passwd)
[ -n "$U" ] || exit 0
# (item 3) the desktop user joins the aicore group.
if getent group aicore >/dev/null 2>&1; then
  id -nG "$U" 2>/dev/null | tr ' ' '\n' | grep -qx aicore ||
    usermod -aG aicore "$U" 2>/dev/null || true
fi
# (item 4) autologin -> this machine's real user, dashboard session.
CONF=/etc/lightdm/lightdm.conf.d/60-aicore-autologin.conf
WANT="autologin-user=$U"
if ! grep -q "^$WANT\$" "$CONF" 2>/dev/null; then
  mkdir -p /etc/lightdm/lightdm.conf.d
  cat > "$CONF" <<EOF
# AI Core installed first screen (browsermode5): an installed
# system lands in the desktop — and on the dashboard — exactly
# like live mode. Written by aicore-autologin.service for the
# machine's first user; edit or remove this file to change it.
[Seat:*]
autologin-user=$U
autologin-user-timeout=0
user-session=openbox
EOF
  echo "aicore-autologin: installed first screen -> $U"
fi
exit 0
