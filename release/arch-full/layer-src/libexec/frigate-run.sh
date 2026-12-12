#!/bin/sh
# frigate-run.sh — the aicore-frigate service body (Arch track).
#
# Arch form of the bm6 shape: podman is this base's container
# runtime (it ships in the image; there is no docker daemon).
# Loads the staged Frigate image into podman on first run (the
# image tar ships in the payload — Frigate's supported
# distribution IS the container image), regenerates the config
# from this node's own cameras, and runs Frigate in the
# foreground as the container aicore-frigate.
#
# Ports (LOOPBACK ONLY, D-2 as applied to this base by the
# rev4.2 F-1 repair, 2026-12-12): every published port binds
# 127.0.0.1 — 5000 unauthenticated API (the collector probes
# it), 8971 the Frigate UI, 8554 RTSP restream. Before rev4.2
# these bound all interfaces with Frigate 0.16.3
# (CVE-2026-25643) inside — the Stage-3 VM test finding; the
# staged image is now the 0.18.4 line, pinned in
# stage-payload.sh, and the battery's frigate_loopback check
# grades the binds + the version live.
set -eu
IMG_TAR=/usr/share/aicore/frigate/frigate-image.tar
IMG_TAG=aicore/frigate:local
mkdir -p /var/lib/aicore/frigate/media /var/lib/aicore/frigate/config
# Frigate generates /config/.jwt_secret mode 644; keep the
# config dir itself owner-only so the secret is not readable
# by every local account (rev4 security pass, 2026-12-11).
chmod 750 /var/lib/aicore/frigate/config
if ! podman image exists "$IMG_TAG"; then
  if [ -f "$IMG_TAR" ]; then
    podman load -i "$IMG_TAR"
    # tag whatever the tar carried under the local name
    SRC=$(podman images --format '{{.Repository}}:{{.Tag}}' | grep -i frigate | head -1 || true)
    [ -n "$SRC" ] && [ "$SRC" != "$IMG_TAG" ] && podman tag "$SRC" "$IMG_TAG" || true
  fi
fi
podman image exists "$IMG_TAG"
python3 /usr/libexec/aicore/frigate-config.py || true
DEVICES=""
for d in /dev/video*; do
  [ -e "$d" ] && DEVICES="$DEVICES --device $d:$d"
done
exec podman run --rm --name aicore-frigate \
  --shm-size=256m \
  $DEVICES \
  -v /var/lib/aicore/frigate/config:/config \
  -v /var/lib/aicore/frigate/media:/media/frigate \
  -v /etc/localtime:/etc/localtime:ro \
  -p 127.0.0.1:5000:5000 -p 127.0.0.1:8971:8971 -p 127.0.0.1:8554:8554 \
  "$IMG_TAG"
