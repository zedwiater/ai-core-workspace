# Expectation table — AI Core, Arch (Omarchy-based) track (template)

> ALL threshold numbers are PROPOSED (spec SS3) — the owner's red pen pending.
> Nothing in this table is a promise until measured on this hardware.

## What this machine is promised
- Script floor: deterministic daily asks (time, date, hostname, disk, uptime)
  answered locally in <=1 s (PROPOSED SS3.2), network or no network.
- Dashboard serve: the dashboard answers on loopback :8099; wider serving
  is a deliberate opt-in (AICORE_DASHBOARD_BIND), not a default.
- Backend-first registry: a function counts as installed only with
  (a) backend pipe, (b) state read, (c) receipt, (d) dashboard surface (SS2).
- A model is ALWAYS seated, sized to this hardware (the bundled
  CPU-floor seat at minimum), answering on loopback only.

## The desktop on this track
- Dashboard-as-desktop: Hyprland compositor + one Quickshell shell
  process (bar, tray, clock) around the dashboard window — the
  Omarchy donor pattern, re-pointed at the AI Core registry.
- Control backend: NOT installed on this base. /api/control on the
  dashboard answers the structured not-installed state; control pipes
  are per-install add-ons bound to a specific home system.

## Honest asymmetries on this track (not hidden)
- GPU/AI payload: ships as AI Core payload (bundled pinned OR net-puller,
  hash-checked, fallback to bundled) — identical on both tracks (SS2.5).
- Rolling base: Arch moves; this image pins the package set it was
  built from. Package auto-update runs in the background via the
  aicore-autoupdate timer; a pending kernel is reported, never
  auto-rebooted into.
- Seat (Layer 4): the bundled floor seat always answers; larger seats
  are offered ONLY if census + live battery pass SS3 on this hardware.
  Otherwise: floor seat + outflow, said in advance.
- Continuity: internet cut -> floor works; seat killed -> floor works;
  dashboard down -> backend pipes still answer scripts.

## Holds (owner's, held-but-visible)
- sudo is the owner's hand (see /etc/sudoers.d/aicore — narrow grants only).
- Publishing/sending is red-pen: no automated grant exists.
