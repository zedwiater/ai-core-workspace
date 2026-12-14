#!/bin/sh
# verify-install-source.sh — BUILD-SIDE gate for final-revision
# gate 10/18 (metal, 2026-12-13): verify the install source —
# FULL SQUASHFS DECOMPRESS — before the image is called built.
#
# Why this lives in the build, not only in the rig: on
# 2026-12-13 the stick carried a corrupt dd write; the
# installer partitioned (wiping the prior OS) and only then
# discovered the source was unreadable. The build-side leg
# proves the squashfs INSIDE the built ISO decompresses
# whole, so a corrupt build artifact never ships. (The
# stick-write leg is graded separately: hash the ISO on the
# target after dd, read-back — the transfer discipline. The
# installer leg — verify before partitioning — is an
# installer/preseed gate, carried in the gates doc.)
#
# Placement: in release/debian-browsermode/build.sh, AFTER
# `lb build` and BEFORE the closing `ls -lh ./*.iso &&
# sha256sum` line — i.e. replace that tail with:
#
#   lb build
#   ./verify-install-source.sh ./*.iso
#   ls -lh ./*.iso && sha256sum ./*.iso
#
# A failed verification must fail the build (set -eu is
# already in force in build.sh): no ISO leaves the build
# host with an unverified source.
#
# Method: pull /live/filesystem.squashfs out of the ISO and
# extract it ENTIRELY to scratch. Extraction decompresses
# every data block and fragment; a corrupt block fails the
# extraction. (unsquashfs success is the receipt; the file
# count + byte count are printed for the build record.)
set -eu
ISO="${1:?usage: verify-install-source.sh <iso>}"
command -v xorriso >/dev/null || {
  echo "VERIFY_SOURCE_FAIL: xorriso not on the build host" >&2; exit 1; }
command -v unsquashfs >/dev/null || {
  echo "VERIFY_SOURCE_FAIL: squashfs-tools not on the build host" >&2; exit 1; }
SCRATCH="$(mktemp -d)"
trap 'rm -rf "$SCRATCH"' EXIT INT TERM
xorriso -osirrox on -indev "$ISO" \
  -extract /live/filesystem.squashfs "$SCRATCH/filesystem.squashfs" \
  >/dev/null 2>&1
[ -s "$SCRATCH/filesystem.squashfs" ] || {
  echo "VERIFY_SOURCE_FAIL: no /live/filesystem.squashfs in $ISO" >&2; exit 1; }
unsquashfs -d "$SCRATCH/root" -f "$SCRATCH/filesystem.squashfs" \
  >/dev/null
FILES="$(find "$SCRATCH/root" -type f | wc -l)"
BYTES="$(du -sb "$SCRATCH/root" | cut -f1)"
echo "VERIFY_SOURCE_OK iso=$ISO files=$FILES bytes=$BYTES (full decompress, no errors)"
