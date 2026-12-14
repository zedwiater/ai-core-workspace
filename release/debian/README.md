# AI Core — Debian 13 track (Full OS segment, non-Arch twin)

One OS, two substrates (addendum SS3): this track expresses the SAME
base-agnostic AI Core layer (`release/common/aicore-layer/`) on Debian 13
via live-build — exact manifest, chroot bake-in hook, includes.chroot
carrying the layer. Threshold numbers everywhere are PROPOSED (spec SS3),
Zak's red pen pending.

- `config/package-lists/aicore.list.chroot` — the exact manifest; every
  package justified in `MANIFEST-JUSTIFICATION.md`.
- `config/package-lists/aicore-desktop.list.chroot.optional` — conventional-
  shell desktop for the Full OS frame; NOT active by default (least bloat,
  SS2.6); Hyprland/Quickshell parity is NOT claimed on this track.
- `config/hooks/normal/0100-aicore-bakein.hook.chroot` — runs the shared
  `install-layer.sh` in the chroot and enables the four aicore units.
- `config/includes.chroot/usr/share/aicore/layer-src/` — the layer source
  the hook installs (units, polkit/sudoers policy, greeter, census, floor,
  dashboard, payload selector, guidance corpus).
- `build.sh` — `lb config` (trixie, amd64, iso-hybrid) + `lb build`.

Install path (user): boot the ISO -> live session -> AI Core greeter runs
census -> tier formation -> expectation table -> payload mode choice
(bundled default / net-puller, /etc/aicore/payload-mode.conf).
<!-- APPEND to release/debian/README.md (repo, PC) at fold time.
     This is the cross-reference the next revision's builder
     cannot miss. Do not edit the gates doc to point back;
     the pointer lives here, in the Debian build doc. -->

## Final-revision acceptance gates (2026-12-14)

The next Debian revision is accepted against
`release/FINAL-REVISION-GATES-20261214.md` (repo root of the
release tree) with its 20-gate checklist in
`release/FINAL-REVISION-GATES-CHECKLIST-20261214.md`. Those
gates come from the 2026-12-13/14 metal test of the bm6
respin on the owner's Chromebook and are ACCEPTANCE, not
advice: a gate passes only with a receipt from the metal.
Five of them are wired into the first-boot battery
(`ucm_modes_sink`, `install_source_verify`,
`image_completeness`, `seat_state_refresh`,
`ha_requirement_closure`) and one into this build
(`verify-install-source.sh`, run by build.sh after
`lb build`). The rest are code and installer gates, itemized
in the gates doc with their repro receipts.
