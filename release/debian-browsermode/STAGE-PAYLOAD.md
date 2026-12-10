# Staging the binary payload (herdr / registry / GLOSSARY / harness)

The browser-mode tree carries three payload items that do not live
in git (see config/includes.chroot/usr/share/aicore/payload/
PAYLOAD.md for the pinned hashes):

- usr/bin/herdr (24 MB binary, pinned PC-reference build)
- usr/share/aicore/payload/registry.json + GLOSSARY.md
- usr/share/aicore/harness/*.py (explainer modules)

Stage them into the guest build tree BEFORE running build.sh:
copy from the named PC sources, verify sha256 against PAYLOAD.md,
and place under config/includes.chroot at the paths above
(herdr mode 755, data 644, harness 755). The 2026-12-08 rebuild
moved them PC -> LAB guest as gzip+base64 chunks over the
vm_helper agent channel (the guest cannot fetch arbitrary host
ports: the PC's ufw drops them; the agent channel is the working
door), each file sha256-verified in the guest after decode.

## Browsermode3 payload (2026-12-09)

Seat + tailscale staging happens IN the LAB guest before build.sh:
the guest downloads model.gguf (HuggingFace) and tailscale_1.106.4
_amd64.tgz directly (guest internet verified), sha256-checked
against the values pinned in PAYLOAD.md (the PC downloaded the same
files first and the hashes were cross-checked identical); llama.cpp
is built in-guest from the pinned commit (PC binaries need
GLIBC_2.43 > trixie 2.41) and its binaries+libs are placed under
config/includes.chroot/usr/share/aicore/seat/. Tailscale binaries
land in usr/bin + usr/sbin. Per-file hashes are recorded in the
build record.

## Browsermode4 payload (2026-12-10)

Bitwarden desktop (C10 — named by Zak, not in Debian): in the LAB
guest before build.sh, download the official Linux .deb from
Bitwarden (https://vault.bitwarden.com/download/?app=desktop&
platform=linux&variant=deb), record its sha256 in the build
record, and place it at
config/includes.chroot/opt/bitwarden/bitwarden.deb. The chroot
hook 0200-bitwarden installs it with apt dep resolution; if the
payload is absent the hook says BITWARDEN_ABSENT and the image
carries the web-vault launcher instead (named gap, never silent).
