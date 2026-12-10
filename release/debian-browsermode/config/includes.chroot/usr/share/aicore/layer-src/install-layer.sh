#!/bin/sh
# install-layer.sh — install the base-agnostic AI Core baked-in layer.
# Same script on both tracks (Arch track calls it from its installer hooks;
# Debian track calls it from a live-build chroot hook and, for the LAB proof,
# directly in the guest). Namespaced: units aicore-*, user/group aicore,
# state /var/lib/aicore. It touches nothing outside the aicore namespace.
set -eu
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
# system user/group (the OS-design principal, spec SS1)
getent group aicore >/dev/null || groupadd --system aicore
id aicore >/dev/null 2>&1 || useradd --system --gid aicore --home-dir /var/lib/aicore --shell /usr/sbin/nologin aicore
# State dir (browsermode5, BM4 fix item 3): root:aicore, mode
# 2775 — setgid so every file created here lands in group
# aicore, group-writable so the DESKTOP user (seated in the
# aicore group by aicore-autologin / the greeter) can write the
# state the adjustment tools exist to adjust. BM4 shipped this
# root-owned and aicore-adjust crashed for the desktop user.
install -d -o root -g aicore -m 2775 /var/lib/aicore
# The live user joins the aicore group by name at bake-in (the
# account itself is created by live-config at boot; group
# membership by name resolves then). Installed users are added
# by aicore-autologin.service before their first session.
if getent group aicore | grep -q "aicore:"; then
  grep -q "^aicore:.*\buser\b" /etc/group ||
    sed -i '/^aicore:/ s/$/,user/' /etc/group || true
fi
install -d /usr/libexec/aicore /etc/aicore /usr/share/aicore
install -m755 "$SRC/libexec/floor.py" /usr/libexec/aicore/floor.py
install -m755 "$SRC/libexec/dashboard.py" /usr/libexec/aicore/dashboard.py
install -m755 "$SRC/libexec/census.py" /usr/libexec/aicore/census.py
install -m755 "$SRC/libexec/greeter.sh" /usr/libexec/aicore/greeter.sh
install -m755 "$SRC/libexec/headroom.py" /usr/libexec/aicore/headroom.py
install -m755 "$SRC/libexec/first-boot-test.py" /usr/libexec/aicore/first-boot-test.py
install -m755 "$SRC/libexec/kernel-update-state.py" /usr/libexec/aicore/kernel-update-state.py
install -m755 "$SRC/libexec/collect-image.py" /usr/libexec/aicore/collect-image.py
install -m755 "$SRC/libexec/index.py" /usr/libexec/aicore/index.py
install -m755 "$SRC/libexec/audio-diag.py" /usr/libexec/aicore/audio-diag.py
install -m755 "$SRC/libexec/live-loops.py" /usr/libexec/aicore/live-loops.py
install -m755 "$SRC/libexec/local-control.py" /usr/libexec/aicore/local-control.py
install -m755 "$SRC/libexec/autologin-setup.sh" /usr/libexec/aicore/autologin-setup.sh
install -m755 "$SRC/libexec/aicore-adjust" /usr/local/bin/aicore-adjust
install -m755 "$SRC/libexec/aicore-seat" /usr/local/bin/aicore-seat
install -m755 "$SRC/libexec/payload-select.sh" /usr/libexec/aicore/payload-select.sh
for u in aicore-greeter aicore-census aicore-floor aicore-dashboard aicore-firstboot aicore-seat aicore-live-loops aicore-autologin aicore-control; do
  install -m644 "$SRC/systemd/$u.service" "/etc/systemd/system/$u.service"
done
install -m644 "$SRC/systemd/aicore-kernel-update-state.service" /etc/systemd/system/aicore-kernel-update-state.service
install -m644 "$SRC/systemd/aicore-kernel-update-state.timer" /etc/systemd/system/aicore-kernel-update-state.timer
install -m644 "$SRC/polkit/49-aicore.rules" /etc/polkit-1/rules.d/49-aicore.rules
install -m440 "$SRC/sudoers/aicore" /etc/sudoers.d/aicore
install -m644 "$SRC/etc-aicore/payload-mode.conf" /etc/aicore/payload-mode.conf
install -m644 "$SRC/etc-aicore/expectations-template.md" /etc/aicore/expectations-template.md
if [ -d "$SRC/dashboard-ui" ]; then
  rm -rf /usr/share/aicore/dashboard-ui
  cp -r "$SRC/dashboard-ui" /usr/share/aicore/dashboard-ui
fi
if [ -d "$SRC/harness-image" ]; then
  rm -rf /usr/share/aicore/harness-image
  cp -r "$SRC/harness-image" /usr/share/aicore/harness-image
fi
if [ -d "$SRC/guidance-corpus" ]; then
  rm -rf /usr/share/aicore/guidance-corpus
  cp -r "$SRC/guidance-corpus" /usr/share/aicore/guidance-corpus
fi
# bundled payload artifact (small real artifact tonight: the floor scripts)
install -d /usr/share/aicore/payload
tar -czf /usr/share/aicore/payload/floor-scripts.tar.gz -C "$SRC/libexec" floor.py dashboard.py greeter.sh
( cd /usr/share/aicore/payload && sha256sum floor-scripts.tar.gz > payload-manifest.sha256 )
systemctl daemon-reload
echo "LAYER_INSTALL_OK units=4 user=aicore corpus=$(ls /usr/share/aicore/guidance-corpus 2>/dev/null | wc -l)"
