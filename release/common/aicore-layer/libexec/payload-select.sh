#!/bin/sh
# payload-select — GPU/AI stack is AI Core PAYLOAD, not the distro's (addendum SS2.5).
# /etc/aicore/payload-mode.conf: PAYLOAD_MODE=bundled|net-puller
# bundled: verify pinned payload vs sha256 manifest. net-puller: download to staging,
# hash-check EVERY artifact; ANY failure -> fall back to bundled known-good.
# Scope tonight: selector + verification logic with a small real bundled artifact
# (floor-scripts tarball); full seat-weight payload does not ship in this segment.
set -u
CONF=/etc/aicore/payload-mode.conf
BUNDLED=/usr/share/aicore/payload
STAGE=/var/lib/aicore/payload-stage
MODE=bundled
[ -f "$CONF" ] && . "$CONF"
mkdir -p "$STAGE"
verify_dir() { ( cd "$1" && sha256sum -c payload-manifest.sha256 ) >/dev/null 2>&1; }
case "$MODE" in
  bundled)
    if verify_dir "$BUNDLED"; then echo "PAYLOAD_OK mode=bundled verified=sha256 source=$BUNDLED"; exit 0; fi
    echo "PAYLOAD_FAIL mode=bundled reason=bundled-manifest-mismatch" >&2; exit 1 ;;
  net-puller)
    URLS_FILE=/etc/aicore/payload-urls.txt; ok=1
    [ -f "$URLS_FILE" ] || ok=0
    if [ "$ok" = 1 ]; then
      while read -r url want_sha name; do
        [ -n "$url" ] || continue
        curl -fsSL -o "$STAGE/$name" "$url" || { ok=0; break; }
        got=$(sha256sum "$STAGE/$name" | cut -d' ' -f1)
        [ "$got" = "$want_sha" ] || { ok=0; break; }
      done < "$URLS_FILE"
    fi
    if [ "$ok" = 1 ]; then echo "PAYLOAD_OK mode=net-puller verified=sha256 source=$STAGE"; exit 0; fi
    echo "PAYLOAD_FALLBACK mode=net-puller failed; falling back to bundled known-good" >&2
    if verify_dir "$BUNDLED"; then echo "PAYLOAD_OK mode=bundled(fallback) verified=sha256 source=$BUNDLED"; exit 0; fi
    echo "PAYLOAD_FAIL mode=net-puller+fallback reason=both-unverified" >&2; exit 1 ;;
  *) echo "PAYLOAD_FAIL reason=unknown-mode:$MODE" >&2; exit 1 ;;
esac
