#!/bin/sh
# build.sh — assemble + build the AI Core Arch full-package ISO.
# Runs as root in the Arch build guest (archlab). Inputs:
#   this tree (from git) at $HERE
#   staged payload in $HERE/stage/ (see stage-payload.sh; NOT in git)
# Method: the archiso RELENG profile is the skeleton (bookshelf —
# Arch's own installer image machinery); AI Core replaces the
# package list with releng+additions, seds the identity, and
# overlays its airootfs. Output: $HERE/out/aicore-arch-*.iso
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
STAGE="$HERE/stage"
PROF="$HERE/profile-built"
MODEL_SHA=74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db
MODEL_URL="https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"

for f in "$STAGE/herdr" "$STAGE/llama/llama-server" "$STAGE/harness" \
         "$STAGE/registry.json" "$STAGE/bin/aicore-herdr"; do
  [ -e "$f" ] || { echo "BUILD_FAIL staged payload missing: $f (run stage-payload.sh on the PC first)"; exit 1; }
done

# --- seat weights (bundled payload; hash-pinned, addendum SS2.5)
mkdir -p "$STAGE/seat"
if [ ! -f "$STAGE/seat/model.gguf" ]; then
  curl -fL -o "$STAGE/seat/model.gguf" "$MODEL_URL"
fi
echo "$MODEL_SHA  $STAGE/seat/model.gguf" | sha256sum -c -

# --- assemble the profile from releng
rm -rf "$PROF" "$HERE/work"
cp -r /usr/share/archiso/configs/releng "$PROF"
# packages: releng base + AI Core additions, deduped, comments out
{ grep -v '^\s*#' "$PROF/packages.x86_64" | grep -v '^\s*$'
  grep -v '^\s*#' "$HERE/profile/packages.add" | grep -v '^\s*$'
} | sort -u > "$PROF/packages.x86_64.new"
mv "$PROF/packages.x86_64.new" "$PROF/packages.x86_64"
# identity
sed -i \
  -e 's/^iso_name=.*/iso_name="aicore-arch"/' \
  -e 's/^iso_label=.*/iso_label="AICORE_'$(date +%Y%m%d)'"/' \
  -e 's/^iso_publisher=.*/iso_publisher="AI Core"/' \
  -e 's/^iso_application=.*/iso_application="AI Core OS (Arch track, full package)"/' \
  "$PROF/profiledef.sh"

# AI Core payload executables: mkarchiso copies the profile airootfs
# with cp -af --no-preserve=ownership,mode, so binaries build.sh placed
# there land 644 in the squashfs unless file_permissions restores them
# (measured on the 2026.12.10 image: /usr/bin/herdr and the seat's
# llama-* binaries lost their exec bit; aicore-seat crash-looped
# 203/EXEC). Every other profile-placed script is re-installed -m755
# by the chroot customize/install-layer steps, so only these need it.
cat >> "$PROF/profiledef.sh" <<'PERMEOF'
file_permissions+=(
  ["/usr/bin/herdr"]="0:0:755"
  ["/usr/share/aicore/seat/llama-server"]="0:0:755"
  ["/usr/share/aicore/seat/llama-completion"]="0:0:755"
  ["/usr/share/aicore/seat/llama-cli"]="0:0:755"
)
PERMEOF

AI="$PROF/airootfs"
# layer + desktop + install machinery (canonical sources from git)
mkdir -p "$AI/usr/share/aicore"
cp -r "$HERE/layer-src" "$AI/usr/share/aicore/layer-src"
cp -r "$HERE/desktop" "$AI/usr/share/aicore/desktop"
cp -r "$HERE/install" "$AI/usr/share/aicore/install"
cp "$HERE/profile/packages.add" "$AI/usr/share/aicore/install/packages.txt"
# staged payload
mkdir -p "$AI/usr/bin"
install -m755 "$STAGE/herdr" "$AI/usr/bin/herdr"
cp -r "$STAGE/bin" "$AI/usr/share/aicore/bin"
cp -r "$STAGE/harness" "$AI/usr/share/aicore/herdr-harness"
# The staged harness tree comes from the reference install and
# carries house residue (setup log, PC-only setup script, bytecode
# caches) plus the HOUSE registry as its payload fallback. A
# base-agnostic build ships none of that: clean the residue and
# swap in the base registry (the layer's own modules, from git).
rm -rf "$AI/usr/share/aicore/herdr-harness/harness/__pycache__" \
       "$AI/usr/share/aicore/herdr-harness/setup.log" \
       "$AI/usr/share/aicore/herdr-harness/setup-on-pc.sh"
install -m644 "$HERE/payload/base-registry.json" \
  "$AI/usr/share/aicore/herdr-harness/payload/registry.json"
mkdir -p "$AI/usr/share/aicore/payload"
install -m644 "$HERE/payload/base-registry.json" "$AI/usr/share/aicore/payload/registry.json"
# GLOSSARY: the staged copy is the reference install's stack glossary;
# two entries carry private details (a named person's financial goal;
# the house corpus path). Scrub those generically — the terms and
# their mechanics stay, the private facts go. Applied to BOTH copies
# (the payload copy and the harness's payload fallback).
scrub_glossary() {
  sed -e 's/Its scoreboard is Heather'"'"'s \$100,000 house-payoff goal\./Its scoreboard is a household financial goal set by the owner./' \
      -e 's/George'"'"'s knowledge corpus on the PC (~\/george-lab\/basis\/)/the reference install'"'"'s knowledge corpus/' \
      "$1" > "$2"
  chmod 644 "$2"
}
scrub_glossary "$STAGE/GLOSSARY.md" "$AI/usr/share/aicore/payload/GLOSSARY.md"
scrub_glossary "$STAGE/GLOSSARY.md" "$AI/usr/share/aicore/herdr-harness/payload/GLOSSARY.md"
# HARD GUARD: no private identifiers in the shipped payload data or
# the layer. If this trips, the build stops — it does not ship.
# Scope note (stated in the build record): the Herdr harness CODE is
# ACORE's PC-build tooling shipped as-is (as the Debian image did);
# its house-path string defaults are inert in-image because the
# greeter wires its env (AICORE_REGISTRY_JSON / AI_CORE_CLI_STATE)
# at in-image sources, and its house DATA payload (the registry) is
# replaced above. The guard therefore covers all data surfaces plus
# every family identifier anywhere in the tree.
if grep -rI -e 'Wiater' -e 'Heather' -e 'Maddie' -e 'Mitchell' \
     -e 'Gammy' -e 'george_lights' \
     "$AI/usr/share/aicore" "$AI/etc/skel" "$AI/etc/greetd" 2>/dev/null; then
  echo "BUILD_FAIL private identifier found in shipped tree (above)"
  exit 1
fi
if grep -rI -e 'george-lab' -e 'george_lights' \
     "$AI/usr/share/aicore/payload" "$AI/usr/share/aicore/layer-src" \
     "$AI/usr/share/aicore/desktop" "$AI/usr/share/aicore/install" 2>/dev/null; then
  echo "BUILD_FAIL house reference found in shipped data/layer (above)"
  exit 1
fi
echo "PRIVACY_GUARD_OK"
mkdir -p "$AI/usr/share/aicore/seat/lib"
install -m755 "$STAGE/llama"/llama-* "$AI/usr/share/aicore/seat/"
install -m644 "$STAGE/llama/lib/"*.so* "$AI/usr/share/aicore/seat/lib/"
install -m644 "$STAGE/seat/model.gguf" "$AI/usr/share/aicore/seat/model.gguf"
if [ -f "$STAGE/authorized_keys" ]; then
  mkdir -p "$AI/usr/share/aicore/stage"
  install -m644 "$STAGE/authorized_keys" "$AI/usr/share/aicore/stage/authorized_keys"
fi
# greetd + desktop skel (live user is created from skel at build)
install -Dm644 "$HERE/desktop/greetd-config.toml" "$AI/etc/greetd/config.toml"
install -Dm644 "$HERE/desktop/hyprland.lua" "$AI/etc/skel/.config/hypr/hyprland.lua"
install -Dm644 "$HERE/desktop/hyprland.conf" "$AI/etc/skel/.config/hypr/hyprland.conf"
install -Dm644 "$HERE/desktop/quickshell/shell.qml" "$AI/etc/skel/.config/quickshell/shell.qml"
# customize hook
install -m755 "$HERE/profile/airootfs/root/customize_airootfs.sh" "$AI/root/customize_airootfs.sh"

mkdir -p "$HERE/out"
mkarchiso -v -w "$HERE/work" -o "$HERE/out" "$PROF"
ls -la "$HERE/out"
sha256sum "$HERE"/out/*.iso
echo "BUILD_OK"
