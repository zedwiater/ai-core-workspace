# Final Revision Gates — Debian AIOS, from the 2026-12-13/14 metal test

## PLAIN layer (any reader)

Zak's HP Chromebook (Google Dragonair) ran the Debian respin live, the installer
failed, and Muse finished the install by hand-cloning a verified copy of the
system onto the internal drive over SSH. The machine booted and mostly worked.
Zak then worked a punch list with Muse the same night. Almost nothing that
failed was exotic: the failures were unglamorous seams that mature distros
handle by default — file permissions on audio configs, a missing hosts file,
SSH keys that were never generated, a settings page showing yesterday's
first-boot report as if it were live, a help system whose "use the web" trigger
had one phrase written backwards, and an assistant (Goose) that was graded in
the lab but never actually put in the box.

This document is the checklist the next revision must pass ON REAL HARDWARE
before it is called ready. A gate passes only with a receipt from the metal,
not from the build rig: the rig passed several of these while the laptop
failed them, because the rig cannot see what it does not have (a real sound
card, a real user session, real firmware).

The standard for each seam is the behavior of the highly reviewed open-source
distro or tool that owns that seam (Debian's own installer and live system,
upstream OpenBox/labwc defaults, Home Assistant's own packaging). Where our
layer differs from the reviewed upstream behavior, the difference is a defect
until it is justified in writing.

## PRECISE layer (the build runs on this)

Source record: `~/workspace/laptop-repair-20261214/` — GATES.md (live sheet)
plus lane-a-audio.md, lane-b-services.md, lane-c-aistack.md, lane-d-desktop.md.
All findings receipted on the metal 2026-12-14 (node aicore-laptop, Debian 13,
kernel 6.12.121+deb13-amd64, Qwen2.5-3B seated).

### Root causes, by class

1. **Image completeness basics missing** — /etc/hosts shipped 0 bytes;
   /etc/ssh has zero host keys (sshd fails `sshd -t`: "no hostkeys available");
   hostname is the placeholder localhost.localdomain. d-i normally creates all
   three; a live-build image must create them in-image or at first boot.
2. **File-mode defect in payload** — /usr/share/alsa/ucm2/Intel/sof-rt5682/*
   shipped 0640 root:root (11 files; rest of ucm2 is normal). WirePlumber runs
   as the session user, snd_use_case_mgr_open fails, no HiFi profile, PipeWire
   falls back to Dummy Output. Fix modes in the build tree (0644); rig check:
   `alsaucm listcards` non-empty AND a non-Dummy default sink in a session
   running as the unprivileged user.
3. **State that lies** — seat pull (Qwen2.5-3B, hash-verified) never rewrote
   seat-choice.json; /api/tiers and Ask labels hardcode "bundled small model".
   Post-pull state refresh is part of the pull; labels must render the loaded
   model from state, never a constant.
4. **Stale record shown as current** — Setup tab rendered setup-record.json /
   gate-state.json from first boot (04:04, services still starting, contains a
   curl:(6) failure) as live status hours later. Surfaces must re-probe or
   label record age. (Multidimensional-confirmation doctrine, applied to UI.)
5. **Search is two half-bars** — /api/ask = weights + web-as-last-resort, no
   index/memory leg; /api/onesearch = index + web, never called by Ask.
   Refusal detection is a substring list containing "access to real-time"
   while models emit "real-time access" — DDG escalation never fires (live
   repro: refusal shipped as ok answer, 11.7s). Index match is AND-of-all-
   words. Fix: one ask path = weights + ranked index + memory recall + web,
   refusal/escalation matching robust to phrasing, ranked (not AND) index
   scoring. Zak's spec, verbatim intent: one search bar, all four legs, from
   tray Ask and dashboard alike.
6. **Router patience is config-deep only** — tier timeouts now set to doctrine
   via change desk (quick 10s, balanced 40s, deep 120s; snapshot
   loopconfig.json.bak-20261214084218). /api/ask still hardcodes waits and has
   no floor leg (trivial ask measured 14.0s). Floor leg + announced progress
   are code work.
7. **HA venv requirement closure incomplete** — home-assistant-frontend absent
   from the read-only venv; HA cannot self-install (permission denied) so the
   UI 404s while core answers. Pins installed on metal (frontend, openai,
   aiohasupervisor, file-read-backwards, infrared-protocols, rf-protocols,
   androidtvremote2). Still missing: PyTurboJPEG + native lib,
   matter-python-client. Build must ship the full default_config closure or
   trim default_config to what ships.
8. **Goose absent** — no binary, config, dpkg entry, or dashboard reference in
   the respin. The rig-graded Goose build (26/26) never rode this ISO. Goose
   rides the next image or gains a net-pull install path; gate = one real
   end-to-end Goose task via a dashboard control, receipted.
9. **Desktop input config** — OpenBox system rc.xml: Frame context missing the
   stock Right→client-menu bind; bare Super bound nowhere; Print owned by two
   configs (rc.xml scrot + sxhkd flameshot) racing. Fixed on metal (backups
   rc.xml.bak-20261214, sxhkdrc.bak-20261214): Super tap → jgmenu,
   Super+Shift+S → flameshot, frame right-click restored. Build ships the
   corrected configs; visual grade is the owner's. Swap evaluation stands:
   labwc (trixie main 0.8.3) is the only sanctioned trial; Hyprland is not in
   trixie main and is too heavy for the 4-core/7GB floor.
10. **Installer gates carried from 2026-12-13** — verify install source
    (full squashfs decompress) in the rig AND in the installer BEFORE
    partitioning (the 2026-12-13 failure wiped the prior OS, then discovered
    the source was corrupt); installer font/window too small and flow too
    manual (owner verdict); owner password is an explicit install step —
    never an inherited hash of unknown cleartext (clone gap, 2026-12-14).
11. **Frigate note** — :8971 is HTTPS; plain HTTP gets 400. Dashboard links
    must use the right scheme. Frigate itself was healthy on metal.

### The gate rule

The 20 gates live in GATES.md in this folder. A revision is "ready" when
every gate has a same-day metal receipt, including the first-screen rule:
the artifact the user opens is what gets graded, from an actual screenshot
or session, item by item — never a title, never a sibling base, never the rig.
