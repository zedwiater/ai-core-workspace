#!/bin/sh
# scrub-guard.sh — the profile-scrub guard (browsermode6).
#
# Zak's ruling (2026-12-10): the builds are scrubbed of any
# personal setup profile — the image hooks into what the install
# finds, and surfaces THAT. This guard is the bm4/bm5 privacy
# guard extended to the whole class. It scans the ENTIRE shipped
# payload (config/includes.chroot, after payload staging) for:
#
#   class 1  personal/family names and identifiers (names,
#            usernames, emails, account handles)
#   class 2  private filesystem paths of another install
#            (a home directory's private trees)
#   class 3  another install's device/camera/room inventory
#            names (its camera names, its speaker gates, its
#            street-level specifics)
#   class 4  reference-install narrative in user-visible text
#            ("house PC", a named resident AI persona that is
#            not this product's, named seats of another install)
#   class 5  sample state from another install (setup logs,
#            PC-only setup scripts riding in the image)
#
# Any hit fails the build (exit 1) with the file:line list.
# The patterns live in scrub-patterns.txt beside this script so
# the class list is reviewable without reading code. Patterns
# are the profile owner's own identifiers; the file is part of
# the build tooling, NOT shipped in the image.
#
# Payload exclusion (2026-12-12, respin live half): the staged
# CPython tree (usr/share/aicore/python314) is NOT text-scanned.
# It is a provenance-pinned upstream payload - tarball sha256
# in PAYLOAD.md, cross-checked against the release's own
# SHA256SUMS - controlled by hash exactly like the binary
# payloads (frigate tar, seat GGUF) that a text scan cannot
# read anyway. Its upstream contributor names collide with
# classes 1/4 ("George", "Zaki" in CPython's own NEWS/AUTHORS
# files) without being profile content; the first respin
# staging failed the guard on those 6 hits and nothing else.
set -eu
cd "$(dirname "$0")"
TARGET=${1:-config/includes.chroot}
PATTERNS=${2:-scrub-patterns.txt}
if [ ! -f "$PATTERNS" ]; then
  echo "SCRUB_GUARD_NO_PATTERNS $PATTERNS" >&2
  exit 2
fi
HITS=$(grep -rInE -f "$PATTERNS" "$TARGET" 2>/dev/null | grep -v -E "scrub-guard|scrub-patterns" | grep -v -E "usr/share/aicore/python314/" || true)
# class 5: named sample-state files must not exist at all
for f in "$TARGET/usr/share/aicore/herdr-harness/setup.log" \
         "$TARGET/usr/share/aicore/herdr-harness/setup-on-pc.sh"; do
  if [ -e "$f" ]; then
    HITS="${HITS}
$f:1: sample state / PC-only artifact present (class 5)"
  fi
done
if [ -n "$HITS" ]; then
  echo "SCRUB_GUARD_FAIL"
  echo "$HITS" | head -60
  echo "$HITS" | wc -l
  exit 1
fi
echo "SCRUB_GUARD_OK target=$TARGET classes=1-5"
