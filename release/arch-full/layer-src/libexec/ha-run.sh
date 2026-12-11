#!/bin/sh
# ha-run.sh — the aicore-ha service body (Arch track).
#
# Home Assistant ships on this track as its official container
# image, run under podman. Why not the Debian track's venv:
# HA 2025.12 requires Python 3.13 and this base ships Python
# 3.14 — the venv path cannot resolve here, so the container
# (HA's other supported distribution) is the honest Arch form.
# The image tar ships in the payload and is loaded on first
# run. Config lives in /var/lib/aicore/ha-config, seeded by
# the greeter from THIS install (no other install's config).
set -eu
IMG_TAR=/usr/share/aicore/ha/ha-image.tar
IMG_TAG=aicore/home-assistant:local
mkdir -p /var/lib/aicore/ha-config
if ! podman image exists "$IMG_TAG"; then
  if [ -f "$IMG_TAR" ]; then
    podman load -i "$IMG_TAR"
    SRC=$(podman images --format '{{.Repository}}:{{.Tag}}' | grep -i home-assistant | head -1 || true)
    [ -n "$SRC" ] && [ "$SRC" != "$IMG_TAG" ] && podman tag "$SRC" "$IMG_TAG" || true
  fi
fi
podman image exists "$IMG_TAG"
TZNAME=$(cat /etc/timezone 2>/dev/null || echo UTC)
exec podman run --rm --name aicore-ha \
  -v /var/lib/aicore/ha-config:/config \
  -v /etc/localtime:/etc/localtime:ro \
  -e TZ="$TZNAME" \
  -p 8123:8123 \
  "$IMG_TAG"
