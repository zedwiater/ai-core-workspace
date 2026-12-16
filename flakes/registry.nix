# THE REGISTRY IS THE CONFIG — generated from atoms/*/manifest.json by
# tools/render_registry.py. Do not hand-edit; edit a manifest and re-render.
# Zak (2026-12-14): 'I don't want to scour an OS for configs anymore.'
# This list is the system's table of contents. The base is generated from
# it; experiments are entries in a host's composition list, removed by
# deleting the entry — the base cannot be contaminated.
{
  atoms = [
    { name = "backup-update"; category = "foundation"; kind = "drives-it"; purpose = "Backup and updates: the nightly window, the announced reboot, the way back."; }
    { name = "docker"; category = "foundation"; kind = "drives-it"; purpose = "The container engine the house stacks ride on."; }
    { name = "host-base"; category = "foundation"; kind = "drives-it"; purpose = "The thin host itself: kernel, the dezritawre user, boot, disks — the floor every block stands on."; }
    { name = "ssh"; category = "foundation"; kind = "drives-it"; purpose = "Key-only SSH on every door: no passwords, fleet keys only."; }
    { name = "storage"; category = "foundation"; kind = "drives-it"; purpose = "All the disks and what lives on them: the map that makes state persist by placement."; }
    { name = "dns-path"; category = "network"; kind = "declares-and-verifies"; purpose = "Names go to the Pi-hole first: the house DNS path, declared and checked."; }
    { name = "failover"; category = "network"; kind = "declares-and-verifies"; purpose = "If the fiber dies, the house stays up on cell: the AT&T backup path, declared and watched."; }
    { name = "home-link"; category = "network"; kind = "declares-and-verifies"; purpose = "The Muse Home Link by the living-room TV: a fixed network door at .66, declared and health-checked."; }
    { name = "lan"; category = "network"; kind = "declares-and-verifies"; purpose = "The house LAN map: which address belongs to which machine, and a check that reality still matches."; }
    { name = "tailscale"; category = "network"; kind = "drives-it"; purpose = "The tailnet door: every machine reachable by name, key-only, from anywhere."; }
    { name = "wake-on-lan"; category = "network"; kind = "drives-it"; purpose = "Wake a sleeping machine over the wire."; }
    { name = "cameras"; category = "devices"; kind = "declares-and-verifies"; purpose = "Every camera in the house, by name: what it is, where it points, whether it's alive."; }
    { name = "mic"; category = "devices"; kind = "drives-it"; purpose = "The ears: the Brio microphone and the mic-watch loop that never stops listening for the house."; }
    { name = "sensor-ego"; category = "devices"; kind = "declares-and-verifies"; purpose = "Sensor Ego (Sentinel): the resident watcher on the Pi — declared here, driven by its own node's composition."; }
    { name = "video"; category = "devices"; kind = "drives-it"; purpose = "The eyes' plumbing: go2rtc restreaming every camera feed to whatever needs it."; }
    { name = "bitwarden"; category = "services"; kind = "drives-it"; purpose = "Passwords: a Bitwarden vault the house owns (Vaultwarden) plus the desktop client."; }
    { name = "files"; category = "services"; kind = "drives-it"; purpose = "Files as a service: the AI Core file ring and the house's shared folders."; }
    { name = "frigate"; category = "services"; kind = "drives-it"; purpose = "Frigate: the house watches itself — detection, recording, alerts on the real cameras."; }
    { name = "home-assistant"; category = "services"; kind = "drives-it"; purpose = "Home Assistant: the house's switchboard — lights, speakers, people, automations."; }
    { name = "immich"; category = "services"; kind = "drives-it"; purpose = "Immich: the family photo library — six people named, faces enrolled, Yvonne's shared album."; }
    { name = "music-assistant"; category = "services"; kind = "drives-it"; purpose = "Music Assistant: music and announcements on the house speakers (including Mason's meds)."; }
    { name = "print"; category = "services"; kind = "drives-it"; purpose = "The printer just works (CUPS)."; }
    { name = "surfshark"; category = "services"; kind = "declares-and-verifies"; purpose = "Surfshark VPN: present on the PC tonight; declared, because no flake can package a proprietary client."; }
    { name = "dashboard"; category = "tiers"; kind = "drives-it"; purpose = "The dashboard: the system's face — every pipe, loop, seat and delta on one surface."; }
    { name = "goose"; category = "tiers"; kind = "drives-it"; purpose = "Goose: the harness — conversation, model adapter, tool routing between the dashboard and the tiers."; }
    { name = "hermes"; category = "tiers"; kind = "drives-it"; purpose = "Hermes: the frontier door — the gateway that talks to OpenRouter and the messaging platforms."; }
    { name = "mcp-rings"; category = "tiers"; kind = "drives-it"; purpose = "The MCP rings: AI Core's own capability services — coding, files, memory, shell, sound, vision, voice, web."; }
    { name = "router"; category = "tiers"; kind = "drives-it"; purpose = "The router: the always-seated traffic cop for the models. It watches every tier, decides who runs when, swaps task models in and out without ever interrupting one that's working, pauses or pulls plugs when the machine needs room, fixes failing pieces by cycling in a fresh copy, and answers the quick stuff itself — web search and quick actions — while the big brain is still thinking."; }
    { name = "seat-cpp"; category = "tiers"; kind = "drives-it"; purpose = "The seats: George's brains, seated by the .cpp conduit — the deep seat, the organs, the router."; }
    { name = "test-link"; category = "tiers"; kind = "drives-it"; purpose = "The Muse door: a test-only, key-only path that wakes when Muse first reaches for the machine."; }
    { name = "delta-loop"; category = "loops"; kind = "drives-it"; purpose = "Deltas: every failure and change, written down — the survival record and the upgrade list."; }
    { name = "dwell"; category = "loops"; kind = "drives-it"; purpose = "Dwell and learn: the slow pass that turns watching into knowing the house."; }
    { name = "george-loops"; category = "loops"; kind = "drives-it"; purpose = "George's loops: roam, dwell, the watchers and harvesters — the resident's daily round."; }
    { name = "roam"; category = "loops"; kind = "drives-it"; purpose = "Roam: the single live truth feed — one observer, patrolling the cameras."; }
    { name = "sense-inputs"; category = "loops"; kind = "drives-it"; purpose = "Sense inputs: transcripts, snapshots, audio spikes — the raw material the downtime sense loop reads."; }
    { name = "transcript"; category = "loops"; kind = "drives-it"; purpose = "Transcription: every heard word becomes text the system can think with."; }
    { name = "vm-practice"; category = "loops"; kind = "drives-it"; purpose = "VM practice: sandboxes and guest VMs — where the system experiments without touching itself."; }
    { name = "wave-sunday"; category = "loops"; kind = "drives-it"; purpose = "wave-sunday: the dweller/organ stack — LIVE PRODUCTION, the wave harness's home."; }
    { name = "brave"; category = "daily"; kind = "drives-it"; purpose = "Brave: the browser with the Muse extension and Zak's autofill."; }
    { name = "daily-os"; category = "daily"; kind = "drives-it"; purpose = "The daily-driver desktop block: Hyprland, the Omarchy look and keys, the apps pinned to the bar — Omarchy as a guest atom, not the base."; }
    { name = "dictation"; category = "daily"; kind = "drives-it"; purpose = "Dictation: Zak talks, text appears — push-to-talk on the desktop."; }
    { name = "game-stream"; category = "daily"; kind = "drives-it"; purpose = "Sunshine + Moonlight: the PC's screen on any TV in the house."; }
    { name = "obs"; category = "daily"; kind = "drives-it"; purpose = "OBS Studio: recording and streaming for content work."; }
    { name = "screenshot"; category = "daily"; kind = "drives-it"; purpose = "Grab the screen: stills for receipts, support, and the dashboard's eyes."; }
    { name = "sound"; category = "daily"; kind = "drives-it"; purpose = "Sound in and out: PipeWire, the speakers, the house's voice."; }
    { name = "steam"; category = "daily"; kind = "drives-it"; purpose = "Steam and the Sims: the house gaming block."; }
    { name = "task-headroom"; category = "tasks"; kind = "task"; purpose = "Can this box take heavy work right now? The pre-flight check before any compile or batch."; }
    { name = "task-health"; category = "tasks"; kind = "task"; purpose = "Is the stack healthy right now? The production check, as one command with a receipt."; }
    { name = "task-inspect"; category = "tasks"; kind = "task"; purpose = "Look at a thing properly: a unit, a config, a state file — with its provenance printed first."; }
    { name = "task-layout"; category = "tasks"; kind = "task"; purpose = "Move the furniture: switch the machine to a saved layout (deep-work, party, editing) — or back to standard — as one named activation with receipts both ways."; }
    { name = "task-limine-cmdline"; category = "tasks"; kind = "task"; purpose = "Set a kernel command-line parameter on the Omarchy host — the whole limine sequence as one named activation."; }
    { name = "task-logs"; category = "tasks"; kind = "task"; purpose = "Tail a unit's log — the last N lines, with the receipt header."; }
    { name = "task-restart-seat"; category = "tasks"; kind = "task"; purpose = "Restart a seat the safe way: by unit, PID-verified, never a bare pkill."; }
    { name = "task-router"; category = "tasks"; kind = "task"; purpose = "Talk to the router: ask it a question in the search-bar grammar, check the queues, switch a mode, pause/pull/restore a plug, or fresh-cycle a tier — one named command, receipts printed."; }
    { name = "task-update-check"; category = "tasks"; kind = "task"; purpose = "What updates are waiting, per base — the read-only half of the update window."; }
    { name = "task-verify-source"; category = "tasks"; kind = "task"; purpose = "Prove an install source is good BEFORE anything partitions a disk."; }
    { name = "explainer-parity"; category = "knowledge"; kind = "explainer"; purpose = "Explainer: 'fully functional just as it is on the PC right now' — the acceptance criterion, in plain words."; }
    { name = "explainer-registry"; category = "knowledge"; kind = "explainer"; purpose = "Explainer: the registry is the config — how this system is changed."; }
    { name = "explainer-secrets"; category = "knowledge"; kind = "explainer"; purpose = "Explainer: why no secret is ever inside the image, and how secrets arrive at first boot."; }
    { name = "sop-install-os"; category = "knowledge"; kind = "sop"; purpose = "SOP: installing the flake OS onto the PC — verify first, secrets by hand, first boot is the grade."; }
    { name = "sop-limine-cmdline"; category = "knowledge"; kind = "sop"; purpose = "SOP: changing a kernel parameter on the Omarchy PC (the limine way)."; }
    { name = "sop-sudo-hands"; category = "knowledge"; kind = "sop"; purpose = "SOP: root steps are Zak's hands — Muse supplies exact commands, never asks for the password in chat."; }
  ];
  hosts = [ "pc" "vm" ];
}
