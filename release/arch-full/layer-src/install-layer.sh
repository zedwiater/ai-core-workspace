#!/bin/sh
# install-layer.sh — install the base-agnostic AI Core baked-in layer.
# Arch-track copy (the Debian track's twin lives in the debian trees;
# same shapes, Arch specifics: /usr/bin/nologin, pacman auto-update
# units added). Namespaced: units aicore-*, user/group aicore, state
# /var/lib/aicore. It touches nothing outside the aicore namespace.
set -eu
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
# system user/group (the OS-design principal, spec SS1)
getent group aicore >/dev/null || groupadd --system aicore
id aicore >/dev/null 2>&1 || useradd --system --gid aicore --home-dir /var/lib/aicore --shell /usr/bin/nologin aicore
install -d -o root -g aicore -m 2775 /var/lib/aicore
install -d /usr/libexec/aicore /etc/aicore /usr/share/aicore
install -m755 "$SRC/libexec/floor.py" /usr/libexec/aicore/floor.py
install -m755 "$SRC/libexec/dashboard.py" /usr/libexec/aicore/dashboard.py
install -m755 "$SRC/libexec/census.py" /usr/libexec/aicore/census.py
install -m755 "$SRC/libexec/greeter.sh" /usr/libexec/aicore/greeter.sh
install -m755 "$SRC/libexec/headroom.py" /usr/libexec/aicore/headroom.py
install -m755 "$SRC/libexec/first-boot-test.py" /usr/libexec/aicore/first-boot-test.py
install -m755 "$SRC/libexec/kernel-update-state.py" /usr/libexec/aicore/kernel-update-state.py
install -m755 "$SRC/libexec/collect-image.py" /usr/libexec/aicore/collect-image.py
install -m755 "$SRC/libexec/local-control.py" /usr/libexec/aicore/local-control.py
install -m755 "$SRC/libexec/audio-diag.py" /usr/libexec/aicore/audio-diag.py
install -m755 "$SRC/libexec/index.py" /usr/libexec/aicore/index.py
install -m755 "$SRC/libexec/aicore-adjust" /usr/local/bin/aicore-adjust
# the real dashboard UI (dashboard.py serves it from here)
rm -rf /usr/share/aicore/dashboard-ui
cp -r "$SRC/dashboard-ui" /usr/share/aicore/dashboard-ui
# desktop entries: Herdr + Install discoverability on the desktop
install -d /usr/share/applications
install -m644 "$SRC/applications/aicore-herdr.desktop" /usr/share/applications/aicore-herdr.desktop
install -m644 "$SRC/applications/aicore-install.desktop" /usr/share/applications/aicore-install.desktop
install -m755 "$SRC/libexec/autoupdate.sh" /usr/libexec/aicore/autoupdate.sh
install -m755 "$SRC/libexec/aicore-seat" /usr/local/bin/aicore-seat
install -m755 "$SRC/libexec/payload-select.sh" /usr/libexec/aicore/payload-select.sh
for u in aicore-greeter aicore-census aicore-floor aicore-dashboard aicore-firstboot aicore-seat aicore-kernel-update-state aicore-autoupdate aicore-control; do
  install -m644 "$SRC/systemd/$u.service" "/etc/systemd/system/$u.service"
done
for t in aicore-kernel-update-state aicore-autoupdate; do
  install -m644 "$SRC/systemd/$t.timer" "/etc/systemd/system/$t.timer"
done
install -m644 "$SRC/polkit/49-aicore.rules" /etc/polkit-1/rules.d/49-aicore.rules
install -m440 "$SRC/sudoers/aicore" /etc/sudoers.d/aicore
install -m644 "$SRC/etc-aicore/payload-mode.conf" /etc/aicore/payload-mode.conf
install -m644 "$SRC/etc-aicore/expectations-template.md" /etc/aicore/expectations-template.md
if [ -d "$SRC/guidance-corpus" ]; then
  rm -rf /usr/share/aicore/guidance-corpus
  cp -r "$SRC/guidance-corpus" /usr/share/aicore/guidance-corpus
fi
# bundled payload artifact (small real artifact: the floor scripts)
install -d /usr/share/aicore/payload
tar -czf /usr/share/aicore/payload/floor-scripts.tar.gz -C "$SRC/libexec" floor.py dashboard.py greeter.sh
( cd /usr/share/aicore/payload && sha256sum floor-scripts.tar.gz > payload-manifest.sha256 )
systemctl daemon-reload 2>/dev/null || true
echo "LAYER_INSTALL_OK user=aicore corpus=$(ls /usr/share/aicore/guidance-corpus 2>/dev/null | wc -l)"
