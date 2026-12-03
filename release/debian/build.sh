#!/bin/sh
# Build the Debian 13 track live image. Run inside a Debian build host/guest:
#   apt-get install -y live-build debootstrap
#   sh ./build.sh            (detached in the LAB guest: setsid + log)
# live-build config: Debian 13 (trixie), amd64, exact manifest in
# config/package-lists, layer in config/includes.chroot.
set -eu
cd "$(dirname "$0")"
lb clean --purge || true
lb config \
  --distribution trixie \
  --architecture amd64 \
  --binary-images iso-hybrid \
  --archive-areas "main" \
  --linux-flavours amd64 \
  --bootappend-live "boot=live components quiet"
lb build
ls -lh ./*.iso 2>/dev/null && sha256sum ./*.iso || echo "BUILD_NO_ISO"
