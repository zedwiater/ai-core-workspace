#!/bin/sh
# aicore-verify-source.sh -- installer leg of final-revision
# gates 10/18 (metal, 2026-12-13/14): verify the install source
# BEFORE partitioning. Wired as partman/early_command by the
# preseed.cfg shipped beside this script in
# config/includes.installer/ (live-build copies that directory
# into the debian-installer initrd). A nonzero exit aborts
# partman, so a corrupt medium can never again be discovered
# only after the prior OS has been wiped.
#
# What this leg proves, honestly bounded: a FULL READ of the
# medium's live/filesystem.squashfs (sha256sum end to end, or
# dd to /dev/null where sha256sum is absent) plus, when
# squashfs-tools is present in the installer environment, an
# unsquashfs -ll metadata walk over every inode. Full
# decompression of every data block does NOT fit the floor's
# RAM (7 GB) inside the installer, so that leg lives on the
# build side instead: release/debian-browsermode/
# verify-install-source.sh, wired into build.sh, decompresses
# the whole squashfs out of the built ISO before it ships.
# This script claims the read+metadata leg only.
SQ=""
for c in /cdrom/live/filesystem.squashfs \
         /live/image/live/filesystem.squashfs \
         /cdrom/live/image/live/filesystem.squashfs; do
  if [ -f "$c" ]; then SQ="$c"; break; fi
done
if [ -z "$SQ" ]; then
  echo "AICORE_SOURCE_VERIFY_FAIL: no live/filesystem.squashfs found on the install medium" >&2
  exit 1
fi
if command -v sha256sum >/dev/null 2>&1; then
  sha256sum "$SQ" >/dev/null || {
    echo "AICORE_SOURCE_VERIFY_FAIL: full read of $SQ failed (sha256sum)" >&2
    exit 1; }
else
  dd if="$SQ" of=/dev/null bs=1048576 2>/dev/null || {
    echo "AICORE_SOURCE_VERIFY_FAIL: full read of $SQ failed (dd)" >&2
    exit 1; }
fi
if command -v unsquashfs >/dev/null 2>&1; then
  unsquashfs -ll "$SQ" >/dev/null 2>&1 || {
    echo "AICORE_SOURCE_VERIFY_FAIL: squashfs metadata walk failed on $SQ" >&2
    exit 1; }
fi
echo "AICORE_SOURCE_VERIFY_OK $SQ"
exit 0
