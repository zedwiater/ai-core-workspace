# Privilege policy — AI Core baked-in principal (Arch track)

Same base-agnostic shapes as the Debian track (addendum §3): systemd
units, system user/group, polkit rules, sudoers.d patterns. Only the
package names differ (see manifest.pacman.txt).

## Identity
- System group `aicore`; service user `aicore` (system account, no
  login shell) owns the router, index, floor, and dashboard services.
- The dashboard desktop session runs as the human user; AI Core
  services never run as the human user.

## Granted by OS design (baked in, spec §1)
- Device/sensor access via udev rules granting group `aicore` on
  camera/mic/serial device classes.
- Service control limited to AI Core's own units via polkit rule
  `49-aicore-units.rules` (org.freedesktop.systemd1.manage-units for
  unit names matching `ai-core-*` only).
- Network/radio state reads; package changes only through the update
  pipe (propose → apply → revert, version read-back).

## Held-but-visible (owner's holds, inside the privilege map)
- **Owner's sudo hand:** no sudoers.d entry grants `aicore` general
  sudo. `sudoers.d/aicore` contains exactly one line, a comment, so the
  hold is visible in the map with its explainer — root steps are the
  owner's, with exact commands supplied.
- **Red pen:** publishing/sending actions are prepare-only for agents;
  the dashboard shows them as held with the reason, never silently
  absent (Muse's-chair refinement).
- These holds are locks the owner chose, not a landlord's permission
  slip (spec §1) — and they are listed in the dashboard's privilege
  explainer surface.

## Agent action rule
No auto-approve (addendum §4): an agent acts only through registered
pipes with privilege bounds; every action returns a receipt; every
failure files a delta.
