# The Flake Registry — the system's table of contents

Zak's rule (2026-12-14): *"I don't want to scour an OS for configs anymore."*
So this list **is** the config. The base is generated from it; adjustments happen
by editing a manifest (or this list's source data) and regenerating — never by
editing a running system. An **experiment** is a flake added to a VM's composition;
delete it from the list and the base is exactly as it was.

**Kinds:** *drives-it* = the flake sets the state. *declares-and-verifies* = the
state lives somewhere a flake cannot reach (the Deco router, the AT&T gateway, a
physical camera); the flake declares what should be true, checks it, and drift
lands as a delta. *task* = a named operation (`nix run .#<name>`). *sop* /
*explainer* = knowledge shipped inside the system, versioned with what it describes.

**62 blocks total**, in 9 categories:

## Foundation — the floor (5)

| Block | Kind | What it is |
|-------|------|------------|
| **backup-update** | drives-it | Backup and updates: the nightly window, the announced reboot, the way back. |
| **docker** | drives-it | The container engine the house stacks ride on. |
| **host-base** | drives-it | The thin host itself: kernel, the dezritawre user, boot, disks — the floor every block stands on. |
| **ssh** | drives-it | Key-only SSH on every door: no passwords, fleet keys only. |
| **storage** | drives-it | All the disks and what lives on them: the map that makes state persist by placement. |

## Network & paths (6)

| Block | Kind | What it is |
|-------|------|------------|
| **dns-path** | declares-and-verifies | Names go to the Pi-hole first: the house DNS path, declared and checked. |
| **failover** | declares-and-verifies | If the fiber dies, the house stays up on cell: the AT&T backup path, declared and watched. |
| **home-link** | declares-and-verifies | The Muse Home Link by the living-room TV: a fixed network door at .66, declared and health-checked. |
| **lan** | declares-and-verifies | The house LAN map: which address belongs to which machine, and a check that reality still matches. |
| **tailscale** | drives-it | The tailnet door: every machine reachable by name, key-only, from anywhere. |
| **wake-on-lan** | drives-it | Wake a sleeping machine over the wire. |

## Devices (4)

| Block | Kind | What it is |
|-------|------|------------|
| **cameras** | declares-and-verifies | Every camera in the house, by name: what it is, where it points, whether it's alive. |
| **mic** | drives-it | The ears: the Brio microphone and the mic-watch loop that never stops listening for the house. |
| **sensor-ego** | declares-and-verifies | Sensor Ego (Sentinel): the resident watcher on the Pi — declared here, driven by its own node's composition. |
| **video** | drives-it | The eyes' plumbing: go2rtc restreaming every camera feed to whatever needs it. |

## Services (8)

| Block | Kind | What it is |
|-------|------|------------|
| **bitwarden** | drives-it | Passwords: a Bitwarden vault the house owns (Vaultwarden) plus the desktop client. |
| **files** | drives-it | Files as a service: the AI Core file ring and the house's shared folders. |
| **frigate** | drives-it | Frigate: the house watches itself — detection, recording, alerts on the real cameras. |
| **home-assistant** | drives-it | Home Assistant: the house's switchboard — lights, speakers, people, automations. |
| **immich** | drives-it | Immich: the family photo library — six people named, faces enrolled, Yvonne's shared album. |
| **music-assistant** | drives-it | Music Assistant: music and announcements on the house speakers (including Mason's meds). |
| **print** | drives-it | The printer just works (CUPS). |
| **surfshark** | declares-and-verifies | Surfshark VPN: present on the PC tonight; declared, because no flake can package a proprietary client. |

## Tiers & models (7)

| Block | Kind | What it is |
|-------|------|------------|
| **dashboard** | drives-it | The dashboard: the system's face — every pipe, loop, seat and delta on one surface. |
| **goose** | drives-it | Goose: the harness — conversation, model adapter, tool routing between the dashboard and the tiers. |
| **hermes** | drives-it | Hermes: the frontier door — the gateway that talks to OpenRouter and the messaging platforms. |
| **mcp-rings** | drives-it | The MCP rings: AI Core's own capability services — coding, files, memory, shell, sound, vision, voice, web. |
| **router** | drives-it | The router: the always-seated traffic cop for the models. It watches every tier, decides who runs when, swaps task models in and out without ever interrupting one that's working, pauses or pulls plugs when the machine needs room, fixes failing pieces by cycling in a fresh copy, and answers the quick stuff itself — web search and quick actions — while the big brain is still thinking. |
| **seat-cpp** | drives-it | The seats: George's brains, seated by the .cpp conduit — the deep seat, the organs, the router. |
| **test-link** | drives-it | The Muse door: a test-only, key-only path that wakes when Muse first reaches for the machine. |

## Loops (8)

| Block | Kind | What it is |
|-------|------|------------|
| **delta-loop** | drives-it | Deltas: every failure and change, written down — the survival record and the upgrade list. |
| **dwell** | drives-it | Dwell and learn: the slow pass that turns watching into knowing the house. |
| **george-loops** | drives-it | George's loops: roam, dwell, the watchers and harvesters — the resident's daily round. |
| **roam** | drives-it | Roam: the single live truth feed — one observer, patrolling the cameras. |
| **sense-inputs** | drives-it | Sense inputs: transcripts, snapshots, audio spikes — the raw material the downtime sense loop reads. |
| **transcript** | drives-it | Transcription: every heard word becomes text the system can think with. |
| **vm-practice** | drives-it | VM practice: sandboxes and guest VMs — where the system experiments without touching itself. |
| **wave-sunday** | drives-it | wave-sunday: the dweller/organ stack — LIVE PRODUCTION, the wave harness's home. |

## Daily apps (8)

| Block | Kind | What it is |
|-------|------|------------|
| **brave** | drives-it | Brave: the browser with the Muse extension and Zak's autofill. |
| **daily-os** | drives-it | The daily-driver desktop block: Hyprland, the Omarchy look and keys, the apps pinned to the bar — Omarchy as a guest atom, not the base. |
| **dictation** | drives-it | Dictation: Zak talks, text appears — push-to-talk on the desktop. |
| **game-stream** | drives-it | Sunshine + Moonlight: the PC's screen on any TV in the house. |
| **obs** | drives-it | OBS Studio: recording and streaming for content work. |
| **screenshot** | drives-it | Grab the screen: stills for receipts, support, and the dashboard's eyes. |
| **sound** | drives-it | Sound in and out: PipeWire, the speakers, the house's voice. |
| **steam** | drives-it | Steam and the Sims: the house gaming block. |

## Tasks — named operations (nix run .#<task>) (10)

| Block | Kind | What it is |
|-------|------|------------|
| **task-headroom** | task | Can this box take heavy work right now? The pre-flight check before any compile or batch. |
| **task-health** | task | Is the stack healthy right now? The production check, as one command with a receipt. |
| **task-inspect** | task | Look at a thing properly: a unit, a config, a state file — with its provenance printed first. |
| **task-layout** | task | Move the furniture: switch the machine to a saved layout (deep-work, party, editing) — or back to standard — as one named activation with receipts both ways. |
| **task-limine-cmdline** | task | Set a kernel command-line parameter on the Omarchy host — the whole limine sequence as one named activation. |
| **task-logs** | task | Tail a unit's log — the last N lines, with the receipt header. |
| **task-restart-seat** | task | Restart a seat the safe way: by unit, PID-verified, never a bare pkill. |
| **task-router** | task | Talk to the router: ask it a question in the search-bar grammar, check the queues, switch a mode, pause/pull/restore a plug, or fresh-cycle a tier — one named command, receipts printed. |
| **task-update-check** | task | What updates are waiting, per base — the read-only half of the update window. |
| **task-verify-source** | task | Prove an install source is good BEFORE anything partitions a disk. |

## Knowledge — SOPs & explainers (6)

| Block | Kind | What it is |
|-------|------|------------|
| **explainer-parity** | explainer | Explainer: 'fully functional just as it is on the PC right now' — the acceptance criterion, in plain words. |
| **explainer-registry** | explainer | Explainer: the registry is the config — how this system is changed. |
| **explainer-secrets** | explainer | Explainer: why no secret is ever inside the image, and how secrets arrive at first boot. |
| **sop-install-os** | sop | SOP: installing the flake OS onto the PC — verify first, secrets by hand, first boot is the grade. |
| **sop-limine-cmdline** | sop | SOP: changing a kernel parameter on the Omarchy PC (the limine way). |
| **sop-sudo-hands** | sop | SOP: root steps are Zak's hands — Muse supplies exact commands, never asks for the password in chat. |


## Layouts — saved compositions (the furniture property)

A layout is a saved composition: the standard layout plus occasion layouts,
each a first-class registry object. Switching is a registry operation —
`nix run .#task-layout -- <name>` activates that layout's generation;
`-- standard` puts the furniture back. Frigate is in every layout.

| Layout | What it's for |
|--------|---------------|
| **standard** | The standard layout: the whole house running as it does tonight. |
| **deep-work** | Blocks unplugged for deep research and large math: the AI stack, the loops and the media containers are off — maximum RAM and CPU free for the work. Frigate stays. |
| **party** | Clear the room for a party: speakers, lights, photos and game streaming up front; the resident brain (seats, loops, Hermes, wave) unplugged and quiet. Frigate stays. |
| **editing** | Video editing layout: desktop, OBS, sound and storage at full stretch; seats, loops and the service containers unplugged so nothing competes for cores or disk. Frigate stays. |

Precise definitions, needs/offers and connector shapes live in each atom's
`manifest.json` — the block surface: compatibility is enforced by connector
shape, the way Scratch enforces it by block shape.
