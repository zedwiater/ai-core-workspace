# TRANSLATOR — Debian track, plain language first

## PLAIN layer
This is the version of the AI operating system for people who don't want Arch.
Same AI Core, calmer base: Debian 13, the stable family the Raspberry Pi also
belongs to. The installer image contains exactly 24 packages plus the AI Core
layer — nothing rides along that no job in the system actually calls. On first
boot the machine greets you itself: it measures what the hardware can honestly
do, forms its tiers, and shows you an expectation table that says what it will
and won't promise — including the honest difference on this track, which is
that the desktop is a plain, conventional shell carrying the AI dashboard,
not the fancy Arch-side shell. The AI's heavy lifting (graphics drivers, model
weights) doesn't come from Debian at all: it ships as our own tested payload,
either pinned inside the image for a fast offline install, or pulled fresh and
checked fingerprint-by-fingerprint, falling back to the pinned copy if anything
doesn't match. The owner's locks stay visible in the design: the machine's AI
can run its own services, but the sudo key stays in the owner's hand, and
nothing publishes or sends without the owner's red pen. All the speed and
capability numbers in this track are proposals until Zak marks them — the
table says so on its face.

## PRECISE layer — plain → code mapping
| Plain phrase | Code / file (worktree ~/ai-core-wt-debian) |
|---|---|
| "contains exactly 24 packages" | release/debian/config/package-lists/aicore.list.chroot (24 non-comment lines) |
| "nothing rides along that no job calls" | release/debian/MANIFEST-JUSTIFICATION.md (package → registry function, spec §2) |
| "greets you, measures the hardware" | release/common/aicore-layer/libexec/greeter.sh → libexec/census.py (house census, verbatim) → /var/lib/aicore/census + expectations.md |
| "tiers + expectation table" | release/common/aicore-layer/etc-aicore/expectations-template.md + systemd/aicore-greeter.service |
| "dashboard on a conventional shell; no Hyprland parity claimed" | expectations-template.md asymmetry section; release/debian/config/package-lists/aicore-desktop.list.chroot.optional (inactive) |
| "payload: pinned OR pulled fresh, hash-checked, fallback" | libexec/payload-select.sh + etc-aicore/payload-mode.conf (addendum §2.5) |
| "AI can run its own services" | polkit/49-aicore.rules (aicore group manages only aicore-* units) |
| "sudo key stays in the owner's hand" | sudoers/aicore (hold stated in-file; one narrow restart grant) |
| "numbers are proposals" | spec §3 PROPOSED flags in expectations template, floor.py battery output, RELEASE.md |
| "baked in, not installed later" | release/debian/config/hooks/normal/0100-aicore-bakein.hook.chroot runs install-layer.sh in the live-build chroot; layer source in config/includes.chroot/usr/share/aicore/layer-src/ |
| "the floor never goes to zero" | libexec/floor.py (deterministic asks, honest soft-fail outside its map) + systemd/aicore-floor.service |

## Reality refresh (2026-12-03)

The Debian twin ships the reality-refresh default in its baked layer: `libexec/reality.py` + `aicore-reality.service` / `aicore-reality.timer` are in the live-build includes (`config/includes.chroot/usr/share/aicore/layer-src/`, byte copies of the common layer) and install with the layer (units=5). Surfaces derive seat/tier statements from the compiled record; on floor hardware it honestly reads: no seats, script floor. See `release/common/TRANSLATOR.md`.
