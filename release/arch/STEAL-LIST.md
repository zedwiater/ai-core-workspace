# Steal-list implementation notes — Omarchy/Arch track (Segment 3a)

Bounded steal list per addendum §2/§4. Upstream: omacom/omarchy,
omacom/omarchy-local-ai, omacom/omarchy-pkgs — all MIT. The fork ships
under the AI Core name; attribution is kept in `NOTICE.omarchy-mit.txt`.
Pinned base: Arch Linux cloud image 20261201.633489 (guest proof) /
Omarchy pinned at fork time on bare metal (addendum §4: pin, never
track upstream HEAD).

| # | Stolen item | What we take | AI Core alignment (addendum §2 mapping) | Lands in our tree |
|---|---|---|---|---|
| 1 | Installer flow | ISO → full-disk (encryption by default) or free-space install in minutes; opinionated, near-zero decisions | Ease metric §2.6: irreducible decisions only (disk, user, network, payload mode) | `release/arch/hooks/` (archiso profile hooks + first-boot greeter trigger) |
| 2 | Quickshell desktop design | One long-running themed shell process: bar, launcher, menus, notifications | Dashboard-as-desktop (spec §1 Layer 2): the shell's brain is the AI Core registry, not a config file | `release/arch/desktop/` notes + dashboard client (shared, base-agnostic) |
| 3 | Agent-launcher pattern | Pick a default agent; CLIs lazy-load on first run | Seat selection by census + threshold (spec §3), NOT a first-boot global default; cloud agents are the outflow tier per task | `release/arch/hooks/ai-core-seat-select.sh` (shape shared with Debian track) |
| 4 | Crash-diagnosis hook | Crash notification → agent walks the core dump | Fails→deltas: any registry-function failure files a delta (function, tier, user intent, joy class); diagnosis routes script-floor runbook → local seat → frontier; outcome receipted; fix becomes an SOP | `release/arch/hooks/ai-core-crash-delta.sh` + unit `ai-core-crash-watch.service` (shape) |
| 5 | Skills system | Agent adjusts config through bounded skills | Skills = registered pipes/SOPs with privilege bounds from the baked-in privilege map; named, explainable, revertible (self-patch-to-before-change) | Registry itself (104 cards) — no new code; policy in `hooks/privilege-policy.md` |
| 6 | Update door | `omarchy update` single door | Update pipe: propose → apply → revert with before/after version read-back (spec §2 Updates row) | `release/arch/hooks/ai-core-update.sh` (shape) |
| 7 | omarchy-local-ai recipe engine contract | Recipe catalog shipped with engine; pinned weights; measured hardware classes; rootless Podman seat sandbox (read-only root, dropped caps, allowlisted devices, authenticated loopback) | Recipes re-pointed at tier balance sheets; hardware class must state sustained bandwidth + resident model class + organ class; Podman boundary adopted as the seat sandbox pattern | `release/arch/payload/recipes/` contract notes + payload selector (§2.5 modes) |

**Does NOT transfer** (addendum §4): upstream's `omarchy agent prompt`
auto-approving unattended mode. AI Core's holds govern agent action:
owner's sudo hand and red pen stay held-but-visible (see privilege policy).
