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
         "$STAGE/registry.json" "$STAGE/bin/aicore-herdr" \
         "$STAGE/stt/whisper-cli" "$STAGE/stt/model.bin" \
         "$STAGE/frigate/frigate-image.tar" "$STAGE/ha/ha-image.tar" \
         "$STAGE/goose/goose" "$STAGE/goose/goose-acp" \
         "$STAGE/cpp-seats/conduit_control"; do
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
  ["/usr/share/aicore/stt/whisper-cli"]="0:0:755"
  ["/usr/share/aicore/cpp-seats/conduit_control"]="0:0:755"
  ["/usr/lib/aicore/goose/goose"]="0:0:755"
  ["/usr/lib/aicore/goose/goose-acp"]="0:0:755"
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

# PROFILE SCRUB (Zak, 2026-12-10: "the builds should be scrubbed
# of my setup profile and just hook into what it finds during
# install"): the staged harness is the reference install's own
# tooling — its code carries that install's narrative (canonical
# house brain), its pane titles ("AI Core - PC") and its probe
# paths (~/george-lab/...). None of that ships. The scrub below
# re-points the harness at THIS node's own state (the collector's
# /var/lib/aicore/dashboard files, the local gate-state) and
# rewrites the narrative to base-agnostic defaults; the extended
# guard after it fails the build if the class survives anywhere
# in the shipped tree, harness code included.
H="$AI/usr/share/aicore/herdr-harness"
python3 - "$H" <<'SCRUBEOF'
import pathlib, sys
H = pathlib.Path(sys.argv[1])
def sub(path, pairs):
    p = H / path
    if not p.exists():
        return
    t = p.read_text()
    for a, b in pairs:
        t = t.replace(a, b)
    p.write_text(t)
sub("harness/common.py", [
    ('DASH = os.path.join(HOME, "george-lab", "dashboard")',
     'DASH = os.environ.get("AICORE_DASH_DIR", "/var/lib/aicore/dashboard")'),
    ('os.path.join(DASH, "gate.json")', '"/var/lib/aicore/gate-state.json"'),
    ('PC ~/george-lab/dashboard/registry.json', "this node's /var/lib/aicore/dashboard/registry.json"),
    ('PC ~/george-lab/dashboard/gate.json', "this node's /var/lib/aicore/gate-state.json"),
    ('they are this machine\'s own live files, because this is the canonical\nbox: the dashboard\'s registry.json and gate.json under ~/george-lab,',
     "they are this machine's own live files: the collector's registry.json\nunder /var/lib/aicore/dashboard and the local gate-state file,"),
    ('shared paths + loaders for the AI Core harness, PC build',
     'shared paths + loaders for the AI Core harness'),
])
sub("harness/overview.py", [
    ('This PC is the CANONICAL machine - the house brain. The',
     'This node is a standalone AI Core machine. The'),
    ('    seats, the Phase 7 gate, the registry and the full',
     '    seat, the registry and the full'),
    ('this PC (~/george-lab/dashboard/gate.json) was', 'this node (/var/lib/aicore/gate-state.json) was'),
    ('~/george-lab/dashboard/gate.json on this PC (the', '/var/lib/aicore/gate-state.json on this node (the'),
    ('this house runs live on this same machine, behind', 'this node runs live on this same machine, behind'),
])
sub("harness/tab_gate.py", [
    ('tab_gate.py — the Gate tab, PC view (spec S9.7)', 'tab_gate.py — the Gate tab (spec S9.7)'),
    ('~/george-lab/dashboard/gate.json directly, at render time, and', '/var/lib/aicore/gate-state.json directly, at render time, and'),
    ('the Phase 7 gate\'s single source of truth is gate.json', "the Phase 7 gate's single source of truth is the gate-state file"),
    ('"~/george-lab/dashboard/gate.json on this machine; it "', '"/var/lib/aicore/gate-state.json on this machine; it "'),
    ('No gate state readable on this PC.', 'No gate state readable on this node.'),
    ("'PC gate.json'", "'this node's gate-state.json'"),
])
sub("harness/tab_vms.py", [
    ('tab_vms.py — the VMs tab, PC view (spec S9.2)', 'tab_vms.py — the VMs tab (spec S9.2)'),
    ("this PC's guest registry as vm_helper reports it", "this node's guest registry as vm_helper reports it"),
    ('VM_HELPER = os.path.join(common.HOME, "george-lab", "loops", "vm_helper.py")',
     'VM_HELPER = os.environ.get("AICORE_VM_HELPER", "/usr/share/aicore/no-vm-helper-on-this-node")'),
    ('(the house tool that owns the registry)', '(the lab tool that owns the registry; not shipped on a standalone node — the tab says so when it is absent)'),
])
sub("harness/tab_crawl.py", [
    ('how much of the house the', 'how much of the node the'),
])
sub("aicore-herdr", [('--label "AI Core - PC"', '--label "AI Core"')])
sub("README.md", [
    ('"AI Core - PC")', '"AI Core")'),
    ('~/george-lab/dashboard/registry.json', '/var/lib/aicore/dashboard/registry.json'),
    ('~/george-lab/dashboard/gate.json', '/var/lib/aicore/gate-state.json'),
])
# STAMP.json describes the reference install registry fetch; the
# shipped payload registry is the base registry (swapped in by
# build.sh), so the stamp would be a false record — remove it.
(H / "payload/STAMP.json").unlink(missing_ok=True)
print("HARNESS_SCRUB_OK")
SCRUBEOF
# the bin/ copy of the herdr launcher carries the same pane label
sed -i 's/--label "AI Core - PC"/--label "AI Core"/' "$AI/usr/share/aicore/bin/aicore-herdr" || true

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
# EXTENDED GUARD (profile-scrub class, 2026-12-10): the reference
# install's profile must not survive ANYWHERE in the shipped tree
# — harness code and panes included, not just data surfaces:
# house paths, the reference install's pane titles and narrative,
# and the family identifiers above. The installed system hooks
# into what its own install found (census / setup record /
# collector state), never a baked profile.
if grep -rI -e 'george-lab' -e 'AI Core - PC' -e 'CANONICAL machine' \
     -e 'house brain' -e 'george_lights' \
     "$AI/usr/share/aicore" 2>/dev/null; then
  echo "BUILD_FAIL profile residue found in shipped tree (above)"
  exit 1
fi
echo "PRIVACY_GUARD_OK"
# --- rev4 payloads: offline STT (bm6 D1/D3), Frigate + HA
# container tars (bm6 expansion spec; podman forms on this
# base), the .cpp conduit (source in $HERE/cpp-seats, binary
# staged), and the D2 sof-rt5682 UCM profile data.
mkdir -p "$AI/usr/share/aicore/stt" "$AI/usr/share/aicore/frigate" \
         "$AI/usr/share/aicore/ha" "$AI/usr/share/aicore/cpp-seats" \
         "$AI/usr/share/aicore/ucm"
cp -a "$STAGE/stt/." "$AI/usr/share/aicore/stt/"
install -m644 "$STAGE/frigate/frigate-image.tar" "$AI/usr/share/aicore/frigate/frigate-image.tar"
install -m644 "$STAGE/ha/ha-image.tar" "$AI/usr/share/aicore/ha/ha-image.tar"
# Goose harness leg (the swap-in build, 2026-12-12): the two
# pinned binaries at their installed path (install-layer.sh
# verifies the hashes again at bake-in/install).
mkdir -p "$AI/usr/lib/aicore/goose"
install -m755 "$STAGE/goose/goose" "$AI/usr/lib/aicore/goose/goose"
install -m755 "$STAGE/goose/goose-acp" "$AI/usr/lib/aicore/goose/goose-acp"
cp -r "$HERE/cpp-seats" "$AI/usr/share/aicore/cpp-seats-src"
mv "$AI/usr/share/aicore/cpp-seats-src"/* "$AI/usr/share/aicore/cpp-seats/"
rmdir "$AI/usr/share/aicore/cpp-seats-src"
install -m755 "$STAGE/cpp-seats/conduit_control" "$AI/usr/share/aicore/cpp-seats/conduit_control"
cp -r "$HERE/ucm/sof-rt5682" "$AI/usr/share/aicore/ucm/sof-rt5682"
# Final-revision gate 2/18 (metal, 2026-12-14): cp -r preserves
# source modes; the board UCM files must be world-readable or
# the session user's WirePlumber cannot open the HiFi profile
# (Debian metal shipped them 0640 -> Dummy Output only).
chmod -R a+rX "$AI/usr/share/aicore/ucm/sof-rt5682"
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
install -Dm644 "$HERE/desktop/foot.ini" "$AI/etc/skel/.config/foot/foot.ini"
install -Dm644 "$HERE/desktop/gtk-settings.ini" "$AI/etc/skel/.config/gtk-3.0/settings.ini"
install -Dm644 "$HERE/desktop/firefox/profiles.ini" "$AI/etc/skel/.mozilla/firefox/profiles.ini"
install -Dm644 "$HERE/desktop/firefox/aicore.default/user.js" "$AI/etc/skel/.mozilla/firefox/aicore.default/user.js"
# customize hook
install -m755 "$HERE/profile/airootfs/root/customize_airootfs.sh" "$AI/root/customize_airootfs.sh"

mkdir -p "$HERE/out"
mkarchiso -v -w "$HERE/work" -o "$HERE/out" "$PROF"
ls -la "$HERE/out"
sha256sum "$HERE"/out/*.iso
echo "BUILD_OK"
