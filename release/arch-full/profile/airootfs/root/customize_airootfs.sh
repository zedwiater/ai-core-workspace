#!/bin/sh
# customize_airootfs.sh — archiso build-time root customization for
# the AI Core Arch image. Runs as root inside the airootfs chroot.
# Bakes in: the live user, the AI Core layer (install-layer.sh), the
# service set, greetd autologin. Anything staged (payload binaries,
# the rig ssh key) arrives under /usr/share/aicore/stage and is
# consumed here; staged material is never in git.
set -e

# --- live user (the owner's seat at the desktop; uid 1000)
useradd -m -G wheel,audio,video,input,storage,network -s /bin/bash aicore || true
# LIVE = DESIGNED (Zak, 2026-12-11): the live session is
# full-power/full-risk BY DESIGN — stock live user (password
# 'aicore'), greetd autologin, in-session sudo below. Utility
# and anonymity first, like Kali: live is the YOLO surface.
# Deep protection applies to the INSTALLED system only, and
# there is no default there: aicore-install.py sets the owner's
# password as a step of the install and refuses to run without
# one (Zak, 2026-12-11: "Remove the default — password set
# during install."). The live credential never survives an
# install: the installer creates the target user fresh with
# the install-set password, and the target's sshd is key-only.
echo 'aicore:aicore' | chpasswd
# live-session sudo (LIVE ONLY: aicore-install never copies this file
# into an installed system; installs get the owner's real password
# through archinstall credentials + the layer's narrow sudoers)
echo 'aicore ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/10-aicore-live
chmod 440 /etc/sudoers.d/10-aicore-live

# --- rig ssh door (test images only): the house VM rig key, staged
# at build time; a distribution build omits stage/ entirely.
if [ -f /usr/share/aicore/stage/authorized_keys ]; then
  install -d -m700 -o aicore -g aicore /home/aicore/.ssh
  install -m600 -o aicore -g aicore /usr/share/aicore/stage/authorized_keys /home/aicore/.ssh/authorized_keys
fi
# sshd: key-only, no root (the live image's one remote door)
printf 'PasswordAuthentication no\nPermitRootLogin no\n' >> /etc/ssh/sshd_config

# --- the AI Core layer, baked in at image level (spec SS1)
sh /usr/share/aicore/layer-src/install-layer.sh

# --- wrappers onto PATH
for w in aicore-floor aicore-explain aicore-herdr; do
  install -m755 "/usr/share/aicore/bin/$w" "/usr/local/bin/$w"
done
install -m755 /usr/share/aicore/install/aicore-install /usr/local/bin/aicore-install

# --- services: base OS + layer
systemctl enable NetworkManager sshd greetd tailscaled bluetooth \
  avahi-daemon podman.socket \
  aicore-census aicore-greeter aicore-floor aicore-dashboard \
  aicore-firstboot aicore-seat aicore-control \
  aicore-live-loops aicore-transcribe aicore-cpp-seat \
  aicore-frigate aicore-ha \
  aicore-autoupdate.timer aicore-kernel-update-state.timer \
  aicore-reboot-window.timer aicore-reboot-announce.timer \
  aicore-goose-bridge aicore-goose.socket

# greetd owns tty1 (releng's root autologin getty would fight it)
rm -f /etc/systemd/system/getty@tty1.service.d/autologin.conf
systemctl disable getty@tty1.service 2>/dev/null || true

# --- locale / time defaults (the installer/owner can change both)
sed -i 's/^#en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/' /etc/locale.gen
locale-gen
echo 'LANG=en_US.UTF-8' > /etc/locale.conf
ln -sf /usr/share/zoneinfo/UTC /etc/localtime

echo "CUSTOMIZE_OK"
