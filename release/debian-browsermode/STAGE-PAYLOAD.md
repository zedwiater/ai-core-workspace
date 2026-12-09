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
