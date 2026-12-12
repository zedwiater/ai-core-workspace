# Expectation table — AI Core, Debian 13 track (template)

> ALL threshold numbers are PROPOSED (spec SS3) — the owner's red pen pending.
> Nothing in this table is a promise until measured on this hardware.

## What this machine is promised
- Script floor: deterministic daily asks (time, date, hostname, disk, uptime)
  answered locally in <=1 s (PROPOSED SS3.2), network or no network.
- Dashboard serve: the dashboard is reachable at :8099 and remotely
  (servable everywhere is the check condition).
- Backend-first registry: a function counts as installed only with
  (a) backend pipe, (b) state read, (c) receipt, (d) dashboard surface (SS2).

## Honest asymmetries on this track (not hidden)
- Desktop: dashboard-as-desktop frame runs on a CONVENTIONAL shell here.
  Hyprland/Quickshell parity with the Omarchy/Arch track is NOT claimed.
- GPU/AI payload: ships as AI Core payload (bundled pinned OR net-puller,
  hash-checked, fallback to bundled) — identical on both tracks (SS2.5).
- Seat (Layer 4): offered ONLY if census + live battery pass SS3 on this
  hardware (first token <=2 s PROPOSED, SS2 coverage, daily battery with
  zero confabulated results). Otherwise: floor + outflow, said in advance.
- Continuity: internet cut -> floor works; seat killed -> floor works;
  dashboard down -> backend pipes still answer scripts.

## Holds (owner's, held-but-visible)
- sudo is the owner's hand (see /etc/sudoers.d/aicore — narrow grants only).
- Publishing/sending is red-pen: no automated grant exists.
