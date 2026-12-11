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
# Sources: ~/archrev4-stage on the PC — the STT payload and the
# Frigate tar are extracted byte-identical from the bm6 ISO
# (hashes in the bm6 PAYLOAD.md and re-verified at staging);
# the HA tar is a docker-save of the official
# ghcr.io/home-assistant/home-assistant:2025.12.5 image; the
# conduit binary is compiled on the PC from the in-git source
# (cpp-seats/conduit_control.cpp in this tree).
R4="$HOME/archrev4-stage"
mkdir -p "$STAGE/stt" "$STAGE/frigate" "$STAGE/ha" "$STAGE/cpp-seats"
cp -a "$R4/rootfs/usr/share/aicore/stt/." "$STAGE/stt/"
install -m644 "$R4/rootfs/usr/share/aicore/frigate/frigate-image.tar" "$STAGE/frigate/frigate-image.tar"
install -m644 "$R4/ha-image.tar" "$STAGE/ha/ha-image.tar"
install -m755 "$R4/conduit_control" "$STAGE/cpp-seats/conduit_control"
echo "77fe153f7cfb6ab2c35314bc6cdfd65cc46c2d694e823e4f5cedea7698567ef2  $STAGE/frigate/frigate-image.tar" | sha256sum -c -
echo "a03779c86df3323075f5e796cb2ce5029f00ec8869eee3fdfb897afe36c6d002  $STAGE/stt/model.bin" | sha256sum -c -
echo "53be37b3547da7013fd145a2cfcdd56def2794f96e08a6794c139e73ad6aa071  $STAGE/ha/ha-image.tar" | sha256sum -c -
( cd "$STAGE" && find . -type f ! -name SHA256SUMS -exec sha256sum {} + > SHA256SUMS )
cat "$STAGE/SHA256SUMS"
echo "STAGE_OK"
