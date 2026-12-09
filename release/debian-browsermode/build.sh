#!/bin/sh
# Build the Debian 13 track live image. Run inside a Debian build host/guest:
#   apt-get install -y live-build debootstrap
#   sh ./build.sh            (detached in the LAB guest: setsid + log)
# REBUILD 2026-12-08: archive areas gain non-free-firmware (firmware
# payload only - every firmware package is in the justified firmware
# list; no non-free software enters the manifest).
# live-build config: Debian 13 (trixie), amd64, exact manifest in
# config/package-lists, layer in config/includes.chroot.
# debian-installer: live flavour (installs the live system, baked-in
# layer included), text only -- added 2026-12-04 so the image has a
# real install path (Zak's decision, AIOS chat).
set -eu
cd "$(dirname "$0")"
lb clean --purge || true
lb config \
  --distribution trixie \
  --architecture amd64 \
  --binary-images iso-hybrid \
  --archive-areas "main non-free-firmware" \
  --parent-archive-areas "main non-free-firmware" \
  --linux-flavours amd64 \
  --bootappend-live "boot=live components quiet" \
  --debian-installer live \
  --debian-installer-gui false \
  --debian-installer-distribution trixie
lb build
ls -lh ./*.iso 2>/dev/null && sha256sum ./*.iso || echo "BUILD_NO_ISO"
