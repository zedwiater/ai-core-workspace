#!/bin/sh
# stage-payload.sh — run on the PC (the reference Arch install).
# Stages the pinned payload binaries/data into ./stage (NOT in git;
# the Debian track's staging convention). Every artifact is hashed
# into stage/SHA256SUMS so the guest build and the record can verify
# the chain. Sources are the PC's own proven copies (PAYLOAD.md in
# the debian-browsermode tree is the provenance record).
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
STAGE="$HERE/stage"
WS="$HOME/ai-core-workspace"
BM="$WS/release/debian-browsermode/config/includes.chroot/usr/share/aicore"
mkdir -p "$STAGE/llama/lib" "$STAGE/bin"

# herdr — pinned PC-reference build (protected payload; never bloat)
install -m755 /usr/bin/herdr "$STAGE/herdr"
# llama.cpp — the PC's own build (Arch-native; glibc matches this track)
for b in llama-completion llama-server llama-cli; do
  [ -f "$HOME/llama.cpp/build/bin/$b" ] && install -m755 "$HOME/llama.cpp/build/bin/$b" "$STAGE/llama/$b"
done
[ -f "$STAGE/llama/llama-completion" ] && [ -f "$STAGE/llama/llama-server" ]
cp -a "$HOME"/llama.cpp/build/bin/*.so* "$STAGE/llama/lib/" 2>/dev/null || \
  cp -a "$HOME"/llama.cpp/build/src/*.so* "$STAGE/llama/lib/"
# Herdr harness tree + CLI wrappers (committed in the debian tree)
rm -rf "$STAGE/harness"
cp -r "$BM/herdr-harness" "$STAGE/harness"
for w in aicore-floor aicore-explain aicore-herdr; do
  install -m755 "$WS/release/debian-browsermode/config/includes.chroot/usr/local/bin/$w" "$STAGE/bin/$w"
done
# registry + glossary payload fallbacks (harness panes read these)
install -m644 "$HOME/george-lab/dashboard/registry.json" "$STAGE/registry.json"
install -m644 "$HOME/aicore-harness/payload/GLOSSARY.md" "$STAGE/GLOSSARY.md"
# rig ssh key (the VM rig's public key — test images only)
for cand in "$HOME/george-lab/sensor-ego-v3/state/vm_key.pub" \
            "$HOME/george-lab/state/vm_key.pub" \
            "/mnt/community-storage/vms/george/state/vm_key.pub"; do
  if [ -f "$cand" ]; then install -m644 "$cand" "$STAGE/authorized_keys"; break; fi
done
# --- rev4 payloads (browsermode6 parity): offline STT payload,
# Frigate + HA container tars, and the .cpp conduit binary.
# Sources: ~/archrev4-stage on the PC — the STT payload is
# extracted byte-identical from the bm6 ISO (hashes in the bm6
# PAYLOAD.md and re-verified at staging); the conduit binary
# is compiled on the PC from the in-git source
# (cpp-seats/conduit_control.cpp in this tree).
# rev4.2 (2026-12-12, the F-1/F-2 repair): the Frigate tar is
# NO LONGER the bm6-extracted 0.16.3 (CVE-2026-25643) — it is
# the respin's 0.18.4 tar, the same artifact the Debian track
# ships (community-storage, sha c070025a…). The HA tar is a
# fresh docker-save of the official
# ghcr.io/home-assistant/home-assistant:2026.12.2 image (the
# clean line; 2025.12.5 carried CVE-2026-33045 + the orjson
# set), staged at ~/archrev42-stage/ha-image.tar on the PC.
R4="$HOME/archrev4-stage"
mkdir -p "$STAGE/stt" "$STAGE/frigate" "$STAGE/ha" "$STAGE/cpp-seats" "$STAGE/goose"
cp -a "$R4/rootfs/usr/share/aicore/stt/." "$STAGE/stt/"
install -m644 /mnt/community-storage/vms/george/images/frigate-0.18.4.tar "$STAGE/frigate/frigate-image.tar"
install -m644 "$HOME/archrev42-stage/ha-image.tar" "$STAGE/ha/ha-image.tar"
install -m755 "$R4/conduit_control" "$STAGE/cpp-seats/conduit_control"
echo "c070025a608c367565cfc726ffb211e6893514c8ab0e924bfed3d1fd2d64df45  $STAGE/frigate/frigate-image.tar" | sha256sum -c -
echo "a03779c86df3323075f5e796cb2ce5029f00ec8869eee3fdfb897afe36c6d002  $STAGE/stt/model.bin" | sha256sum -c -
echo "e0eeba7348a069449a5a12a98cd6734c2e297d134d11c3ad1291d60ca2d4b594  $STAGE/ha/ha-image.tar" | sha256sum -c -
# --- Goose harness leg (the swap-in build, 2026-12-12):
# aaif-goose/goose v1.63.0 release binaries. The tarballs are
# fetched once into ~/archrev42-stage (digests = the GitHub
# release API's published sha256) and the extracted binaries
# verify against the PAYLOAD pins — the same pins the Debian
# track ships (PAYLOAD.md, goose section).
GS="$HOME/archrev42-stage"
if [ ! -f "$GS/goose-cli.tar.bz2" ]; then
  curl -fL -o "$GS/goose-cli.tar.bz2" "https://github.com/aaif-goose/goose/releases/download/v1.63.0/goose-x86_64-unknown-linux-gnu.tar.bz2"
fi
if [ ! -f "$GS/goose-acp.tar.gz" ]; then
  curl -fL -o "$GS/goose-acp.tar.gz" "https://github.com/aaif-goose/goose/releases/download/v1.63.0/goose-acp-x86_64-unknown-linux-gnu.tar.gz"
fi
echo "0d05907fc27413e74c9b1cde6d53a3756aeffac6f2ceca17eb161e7030a4ea6e  $GS/goose-cli.tar.bz2" | sha256sum -c -
echo "2f0a9b3a75d7fa6d537392171fe9952bc0e3781a750b3783fbe706a081bd9ff7  $GS/goose-acp.tar.gz" | sha256sum -c -
rm -rf "$GS/gx" && mkdir -p "$GS/gx"
tar xjf "$GS/goose-cli.tar.bz2" -C "$GS/gx"
tar xzf "$GS/goose-acp.tar.gz" -C "$GS/gx"
install -m755 "$GS/gx/goose" "$STAGE/goose/goose"
install -m755 "$GS/gx/goose-acp" "$STAGE/goose/goose-acp"
echo "19b040d3e302afc97141b3fb71c22d0f6c79316bf818e18eb408e156cfa6a5ae  $STAGE/goose/goose" | sha256sum -c -
echo "99f21597450f5fe51f1f2f91324a78c2a05d699c51215379580ed879a673d4f0  $STAGE/goose/goose-acp" | sha256sum -c -
( cd "$STAGE" && find . -type f ! -name SHA256SUMS -exec sha256sum {} + > SHA256SUMS )
cat "$STAGE/SHA256SUMS"
echo "STAGE_OK"
