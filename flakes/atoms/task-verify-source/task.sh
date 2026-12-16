#!/usr/bin/env bash
set -euo pipefail
IMG="${1:?usage: task-verify-source <iso-or-squashfs>}"
echo "# verify-source: $IMG"
echo "sha256: $(sha256sum "$IMG" | cut -d' ' -f1)"
WORK=$(mktemp -d)
if file "$IMG" | grep -qi squashfs; then SQ="$IMG";
else
  xorriso -osirrox on -indev "$IMG" -extract /live/filesystem.squashfs "$WORK/fs.squashfs" >/dev/null 2>&1 \
   || xorriso -osirrox on -indev "$IMG" -extract /filesystem.squashfs "$WORK/fs.squashfs" >/dev/null 2>&1 \
   || { echo "RECEIPT FAIL: no squashfs found at the known live paths"; exit 1; }
  SQ="$WORK/fs.squashfs"
fi
n=$(unsquashfs -cat "$SQ" >/dev/null 2>&1 && echo full-read-ok || echo READ-ERROR)
files=$(unsquashfs -ll "$SQ" 2>/dev/null | grep -c '^-' || true)
rm -rf "$WORK"
[ "$n" = "full-read-ok" ] && echo "VERIFY_SOURCE_OK files-listed=$files" || { echo "RECEIPT FAIL: decompress pass hit a read error"; exit 1; }
echo "RECEIPT OK task-verify-source image=$IMG"
