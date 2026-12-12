#!/bin/sh
# frigate-run.sh — the aicore-frigate service body.
#
# Loads the staged Frigate image into Docker on first run (the
# image tar ships in the payload — Frigate's supported
# distribution IS the container image), regenerates the config
# from this node's own cameras, and runs Frigate in the
# foreground as the container aicore-frigate.
#
# Ports — LOOPBACK-BOUND (the owner's D-2 ruling, 2026-12-11):
# once the install has found this node's cameras and the
# config is generated from them (frigate-config.py, below),
# Frigate is set to LOOP BACK: every published port binds
# 127.0.0.1 only, so the service is reachable from this node
# (the dashboard doors and the collector point here) and NOT
# from the LAN. Frigate's :5000 API is unauthenticated by
# Frigate's own design, and the Frigate CVE record (the
# 0.18.4 security fixes) is a list of reasons it must not sit
# on a network: 5000 API, 8971 UI, 8554 RTSP restream — all
# loopback. An owner who wants LAN reach changes the binds
# here, deliberately, in the open.
set -eu
IMG_TAR=/usr/share/aicore/frigate/frigate-image.tar
IMG_TAG=aicore/frigate:local
mkdir -p /var/lib/aicore/frigate/media /var/lib/aicore/frigate/config
if ! docker image inspect "$IMG_TAG" >/dev/null 2>&1; then
  if [ -f "$IMG_TAR" ]; then
    docker load -i "$IMG_TAR"
    # tag whatever the tar carried under the local name
    SRC=$(docker images --format '{{.Repository}}:{{.Tag}}' | grep -i frigate | head -1 || true)
    [ -n "$SRC" ] && [ "$SRC" != "$IMG_TAG" ] && docker tag "$SRC" "$IMG_TAG" || true
  fi
fi
docker image inspect "$IMG_TAG" >/dev/null
python3 /usr/libexec/aicore/frigate-config.py || true
DEVICES=""
for d in /dev/video*; do
  [ -e "$d" ] && DEVICES="$DEVICES --device $d:$d"
done
exec docker run --rm --name aicore-frigate \
  --shm-size=256m \
  $DEVICES \
  -v /var/lib/aicore/frigate/config:/config \
  -v /var/lib/aicore/frigate/media:/media/frigate \
  -v /etc/localtime:/etc/localtime:ro \
  -p 127.0.0.1:5000:5000 -p 127.0.0.1:8971:8971 \
  -p 127.0.0.1:8554:8554 \
  "$IMG_TAG"
