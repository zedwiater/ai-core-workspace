#!/usr/bin/env python3
"""Generate every atom flake + manifest from the inventory data table below.
Single source: this table -> atoms/*/flake.nix, atoms/*/manifest.json,
atoms/*/module.nix, registry.nix, FLAKE-REGISTRY.md.
Inventory provenance: live capture 2026-12-14 (inventory/*.txt) + build records.
"""
import json, os, textwrap

ROOT = os.path.expanduser("~/workspace/ai-core-flakes")
NP = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41"

# kind: drives-it | declares-and-verifies
# provenance: upstream-wrapped | adapted | authored-here
# state: state leg for carried function (parity criterion), where relevant
ATOMS = [
 # ---------------- network ----------------
 dict(name="lan", kind="declares-and-verifies", provenance="authored-here",
   plain="The house LAN map: which address belongs to which machine, and a check that reality still matches.",
   precise="Declares the expected 192.168.68.0/22 map (Deco gateway .1, PC .51, Home Link .66, livingroomV3 .70, Chromecast/TV .74, Roku .76/.83, Hue Bridge .77, hillbilly_front .81, Pi-hole .84, backporchV3 .85, basement_pan .86, Pi 5 .97) plus the PC access-point subnet 10.42.0.1/24. The Deco owns DHCP and reservations, so this atom cannot set them; a verifier probes the map and drift lands as a delta.",
   needs=["Deco LAN (external, owns DHCP)"], offers=["expected-address-map", "drift-delta"],
   connectors=["probe:icmp/arp", "delta-out"],
   inventory="inventory/17-network.txt + house records (reservations)"),
 dict(name="tailscale", kind="drives-it", provenance="upstream-wrapped",
   plain="The tailnet door: every machine reachable by name, key-only, from anywhere.",
   precise="Wraps services.tailscale (captured v1.104.2). PC node dezritawre-oma 100.82.181.57. Tonight's posture carried: no advertised routes, no exit node selected (linode-outpost offers one), Funnel on dezritawre-oma.ts.net, RouteAll=false. Unattended auth key is a provisioned secret (sops), never in the image.",
   needs=["sops:tailscale-auth-key (provisioned at first boot)"], offers=["tailnet-membership", "tailscale-ssh", "funnel:dezritawre-oma"],
   connectors=["net:tailnet", "ssh"],
   inventory="inventory/07-tailscale.txt"),
 dict(name="dns-path", kind="declares-and-verifies", provenance="authored-here",
   plain="Names go to the Pi-hole first: the house DNS path, declared and checked.",
   precise="Declares the expected resolution path captured tonight: PC resolves via 192.168.68.84 (Pi-hole on Pi 4) primary, 1.1.1.3 secondary, Quad9 fallback in systemd-resolved. The Pi-hole is driven by the Pi 4's own composition; this atom declares the path on this host and verifies answers (incl. the George DNS-evidence leg's source). Drift = delta.",
   needs=["Pi-hole at 192.168.68.84 (external node)"], offers=["expected-dns-path", "resolution-verification"],
   connectors=["probe:dns", "delta-out"],
   inventory="inventory/17-network.txt"),
 dict(name="failover", kind="declares-and-verifies", provenance="authored-here",
   plain="If the fiber dies, the house stays up on cell: the AT&T backup path, declared and watched.",
   precise="Declares the expected failover behavior from the records: AT&T pass-through data VPN via Zak's phone profile (Smart Home Manager, Connect On Demand) backs up house fiber; load plan ~40/8 Mbps planning tier; the PC-side fiber-tracker (15 min cadence) verifies by egress-IP signature and reports transitions. The AT&T gateway and phone profile cannot be driven by any flake; this atom declares, and its tracker verifies. Drift/outage = delta + report.",
   needs=["AT&T gateway + phone profile (external, Zak's hands)"], offers=["failover-expectation", "egress-verification"],
   connectors=["probe:egress-ip", "delta-out"],
   inventory="records: house-network topic (failover) + failover-load-plan-20261203.md"),
 dict(name="home-link", kind="declares-and-verifies", provenance="authored-here",
   plain="The Muse Home Link by the living-room TV: a fixed network door at .66, declared and health-checked.",
   precise="Declares the Muse Home Link (HomeLink-FF2B90, ESP32) at its reserved 192.168.68.66 as an AI Core frontier door per the 2026-12-14 brief: network discovery + health are its known commands. The reservation lives in the Deco (declared here, verified by probe). The Muse-side HA instance routing through it is a Muse convenience, not part of this atom. Design-stage: interface surface (local API/MCP vs cloud) is the brief's open question 1, unverified.",
   needs=["Deco reservation for 192.168.68.66 (declared in lan atom)"], offers=["frontier-door-presence", "lan-discovery-leg"],
   connectors=["probe:health", "delta-out"],
   inventory="HOME-LINK-FRONTIER-BRIEF-20261214.md + main-chat receipts 2026-12-14"),
 dict(name="ssh", kind="drives-it", provenance="upstream-wrapped",
   plain="Key-only SSH on every door: no passwords, fleet keys only.",
   precise="Wraps services.openssh with PasswordAuthentication=no (tonight's posture, /etc/ssh/sshd_config.d/10-omarchy-hardening.conf). Authorized keys: zak-termius (Zak's Termius) + the tailnet-pinned Muse key. Dropbear remote LUKS unlock (port 222 on the old host) is NOT carried: the new host's unlock policy is an install-time decision (records), named here as a gap.",
   needs=["tailscale atom (tailnet-pinned key path)"], offers=["ssh:key-only"],
   connectors=["ssh"],
   inventory="inventory/17-network.txt + house records (SSH)"),
 dict(name="wake-on-lan", kind="drives-it", provenance="authored-here",
   plain="Wake a sleeping machine over the wire.",
   precise="Ships the wol tool + an ethtool WoL-enable unit for the wired NIC. GAP: tonight's capture returned no Wake-on line for enp9s0, so whether the current NIC/BIOS actually accepts magic packets is UNVERIFIED-FROM-CAPTURE; the atom drives the OS side and declares the BIOS side as Zak's check.",
   needs=["lan atom"], offers=["wol:magic-packet"],
   connectors=["net:lan"],
   inventory="inventory/17-network.txt (no WoL line returned)"),
 # ---------------- host / desktop / apps ----------------
 dict(name="host-base", kind="drives-it", provenance="authored-here",
   plain="The thin host itself: kernel, the dezritawre user, boot, disks — the floor every block stands on.",
   precise="NixOS-minimal host (the one-language candidate of the base convergence): systemd-boot, btrfs root with snapper-class snapshots, zram swap (tonight: 46G zram), NetworkManager, amdgpu + Vulkan for the RX 6600 XT (Navi 23, HSA_OVERRIDE_GFX_VERSION=10.3.0 for ROCm legs) alongside the RX 550. User dezritawre uid 1000 with the fleet SSH keys. LUKS unlock policy decided at install time (records) — the composition ships the question open, not an answer.",
   needs=[], offers=["host:boot", "user:dezritawre", "gpu:amdgpu-vulkan", "storage-mounts"],
   connectors=["systemd", "nixos-module"],
   inventory="inventory/01,06,16 + boot records"),
 dict(name="daily-os", kind="drives-it", provenance="adapted",
   plain="The daily-driver desktop block: Hyprland, the Omarchy look and keys, the apps pinned to the bar — Omarchy as a guest atom, not the base.",
   precise="Adapts Omarchy's desktop shape onto nixpkgs: Hyprland 0.56 + Quickshell + SDDM autologin for dezritawre, Omarchy keybindings/config layout carried from ~/.config/hypr (autostart.lua, bindings.lua, input.lua, looknfeel.lua, monitors.lua captured by shape). Chromium is the desktop's browser (omarchy-browser, Chromium 155 tonight). This is the daily-os atom of Zak's list: the desktop as a block the lattice can seat on any host.",
   needs=["host-base"], offers=["desktop:hyprland", "session:autologin", "browser:chromium"],
   connectors=["wayland", "systemd-user"],
   inventory="inventory/08-packages.txt + 14-desktop.txt"),
 dict(name="brave", kind="drives-it", provenance="upstream-wrapped",
   plain="Brave: the browser with the Muse extension and Zak's autofill.",
   precise="Wraps nixpkgs brave. Tonight's PC carries Brave (BraveSoftware config present; Muse extension active in Brave per records). Install channel on the old host UNVERIFIED-FROM-CAPTURE (not in pacman -Q output) — the atom standardises on the nixpkgs package.",
   needs=["daily-os"], offers=["browser:brave"],
   connectors=["wayland"],
   inventory="inventory/15-units-detail.txt (Brave config dirs) + records 2026-11-20"),
 dict(name="bitwarden", kind="drives-it", provenance="upstream-wrapped",
   plain="Passwords: a Bitwarden vault the house owns (Vaultwarden) plus the desktop client.",
   precise="Wraps services.vaultwarden + bitwarden-desktop. NOT running on tonight's PC (no container/unit found) — it is in Zak's named list as a block to have ready, not a tonight-function. Verdict will read READY-WITH-NAMED-GAP: ready to activate from the composition, absent from tonight's live function set by the records, not by omission.",
   needs=["host-base"], offers=["vault:passwords"],
   connectors=["https:loopback"],
   inventory="Zak's list 2026-12-14; absence verified in inventory/05-docker.txt + 03-units-user.txt"),
 dict(name="steam", kind="drives-it", provenance="upstream-wrapped",
   plain="Steam and the Sims: the house gaming block.",
   precise="Wraps programs.steam (+ steam-devices udev). Tonight: steam 1.0.0.87 pacman on the PC; Sims 4 + DLC backed up byte-exact to /mnt/storage/backups/sims4-20261214/ (persists-by-placement). Game library state on the old root is re-provisioned by the install path, not by this atom.",
   needs=["daily-os", "storage"], offers=["gaming:steam"],
   connectors=["wayland"],
   inventory="inventory/16-wave-gpu-apps.txt + main-chat backup receipt 2026-12-14"),
 dict(name="game-stream", kind="drives-it", provenance="upstream-wrapped",
   plain="Sunshine + Moonlight: the PC's screen on any TV in the house.",
   precise="Wraps nixpkgs sunshine (host, user service; tonight app-dev.lizardbyte.app.Sunshine + sunshine 2026.914 pacman, ports 47984-48010) and moonlight-qt (client, 6.2.0 tonight).",
   needs=["daily-os"], offers=["stream:game-host", "stream:game-client"],
   connectors=["net:lan", "wayland"],
   inventory="inventory/04-ports.txt + 08-packages.txt"),
 dict(name="obs", kind="drives-it", provenance="upstream-wrapped",
   plain="OBS Studio: recording and streaming for content work.",
   precise="Wraps nixpkgs obs-studio (tonight 32.2.2 pacman). Scenes/profiles live in ~/.config/obs-studio on the old root — re-provisioned by the install path; the atom carries the program.",
   needs=["daily-os"], offers=["app:obs"],
   connectors=["wayland"],
   inventory="inventory/08-packages.txt"),
 dict(name="screenshot", kind="drives-it", provenance="adapted",
   plain="Grab the screen: stills for receipts, support, and the dashboard's eyes.",
   precise="Adapts the Omarchy screenshot path onto grim + slurp + swappy (nixpkgs) with the desktop's keybind shape; the same capture shape the dashboard/Actions snapshot functions use server-side (they read Frigate frames, a different leg — see cameras atom).",
   needs=["daily-os"], offers=["capture:screen"],
   connectors=["wayland"],
   inventory="records: desktop input gates 2026-12-14 (single screenshot owner)"),
 dict(name="print", kind="drives-it", provenance="upstream-wrapped",
   plain="The printer just works (CUPS).",
   precise="Wraps services.printing (CUPS running tonight as a system service).",
   needs=["host-base"], offers=["print:cups"],
   connectors=["net:lan"],
   inventory="inventory/02-units-system.txt"),
 dict(name="surfshark", kind="declares-and-verifies", provenance="authored-here",
   plain="Surfshark VPN: present on the PC tonight; declared, because no flake can package a proprietary client.",
   precise="Tonight surfsharkd runs as a user service + autostart app (Zak's signature endpoint on the TV apps is separate). There is no nixpkgs package for the proprietary client, so this atom DECLARES the expected presence and verifies the daemon; the client binary itself is installed by the install path from the vendor package — named gap, not a silent drop.",
   needs=["daily-os"], offers=["vpn:client-presence"],
   connectors=["probe:process", "delta-out"],
   inventory="inventory/03-units-user.txt"),
 dict(name="docker", kind="drives-it", provenance="upstream-wrapped",
   plain="The container engine the house stacks ride on.",
   precise="Wraps virtualisation.docker (tonight docker 29.9 + compose 5.6, containerd). Carries the engine only; the stacks are their own atoms (frigate, immich, home-assistant, music-assistant).",
   needs=["host-base"], offers=["containers:docker"],
   connectors=["systemd"],
   inventory="inventory/05-docker.txt + 08-packages.txt"),
 # ---------------- house services ----------------
 dict(name="storage", kind="drives-it", provenance="authored-here",
   plain="All the disks and what lives on them: the map that makes state persist by placement.",
   precise="Declares and mounts the captured layout: nvme 465G (LUKS/btrfs root+home on the old host), /mnt/storage = sda1 3.6T ext4 (wave-sunday, frigate media, immich library, backups, nvr), /mnt/community-storage = sdb 476G ext4 (AIOS images). On the new host this atom owns the mounts; the DATA persists by placement — the install path keeps /mnt/storage and /mnt/community-storage untouched. Root-disk state is never assumed: every other atom names its own leg.",
   needs=["host-base"], offers=["mount:/mnt/storage", "mount:/mnt/community-storage", "state-placement-map"],
   connectors=["systemd:mount", "delta-out"],
   inventory="inventory/06-storage.txt"),
 dict(name="files", kind="drives-it", provenance="authored-here",
   plain="Files as a service: the AI Core file ring and the house's shared folders.",
   precise="The file path tonight is the AI Core MCP files ring (ai-mcp-files, part of mcp-rings atom) plus plain filesystem access over SSH/Tailscale. No syncthing or NAS share daemon was found running tonight — named honestly: this atom carries the MCP file leg + declares the shared roots (/mnt/storage, ~/Documents etc.); a sync daemon is a composition choice, not a tonight-function.",
   needs=["mcp-rings", "storage"], offers=["files:mcp", "files:shared-roots"],
   connectors=["mcp:stdio/http", "ssh"],
   inventory="inventory/02-units-system.txt (ai-mcp-files)"),
 dict(name="sound", kind="drives-it", provenance="upstream-wrapped",
   plain="Sound in and out: PipeWire, the speakers, the house's voice.",
   precise="Wraps services.pipewire (+ wireplumber, pulse compat; tonight pipewire 1.6.9). Speakers as endpoints: kitchen + basement Google speakers are reached through Music Assistant / Home Assistant (their atoms), and George's voice clips serve over george-voice-http (seat-cpp/george-loops wiring). sof-rt5682-class laptop audio is a different node's problem (records), not this host's.",
   needs=["host-base"], offers=["audio:pipewire", "audio:endpoints"],
   connectors=["pipewire", "net:lan"],
   inventory="inventory/03-units-user.txt + 08-packages.txt"),
 dict(name="mic", kind="drives-it", provenance="authored-here",
   plain="The ears: the Brio microphone and the mic-watch loop that never stops listening for the house.",
   precise="Authors the mic path: Brio 100 USB capture (brio-cap.service publishes v4l2+ALSA into go2rtc) + mic-watch.service (mic hopper: hey-George calls + emergency audio stamps, sensor-ego-v3/mic_watch.py). Code state rides with the george-lab re-provision (see seat-cpp state leg); segments land in george-lab state (root disk) — re-provisioned-by-script. The Dec 11 segment-writer fault is an open delta against this loop (LOOP-LOCKDOWN-SPEC).",
   needs=["video", "seat-cpp"], offers=["audio:mic-segments", "events:emergency-audio"],
   connectors=["alsa", "go2rtc", "systemd-user"],
   inventory="inventory/03-units-user.txt + 15-units-detail.txt"),
 dict(name="video", kind="drives-it", provenance="adapted",
   plain="The eyes' plumbing: go2rtc restreaming every camera feed to whatever needs it.",
   precise="Adapts the captured stream fabric: go2rtc on the PC (host process, :8554/:8555) restreaming the Pi 5 mediamtx relay (192.168.68.97:8555 paths: basement, hillbilly_front, livingroomV3, backporchV3, basement_pan, roam). go2rtc is a nixpkgs package; the relay itself is the Pi node's atom (declared here as a need).",
   needs=["cameras"], offers=["streams:go2rtc"],
   connectors=["rtsp", "net:lan"],
   inventory="inventory/04-ports.txt + 09-frigate.txt"),
 dict(name="cameras", kind="declares-and-verifies", provenance="authored-here",
   plain="Every camera in the house, by name: what it is, where it points, whether it's alive.",
   precise="The device registry atom. Declares the fleet as captured 2026-12-14: basement (Brio 100 USB on PC), hillbilly_front (outside, via Pi relay), livingroomV3 (the thingino V3 moved to the living room 2026-12-14, at 192.168.68.70 — NO Deco reservation yet, Zak's step; declared here so drift shows), backporchV3 (.85, down since Nov 20, awaiting power cycle), basement_pan (.86, PTZ), roam (go2rtc patrol feed). Cameras are physical: this atom declares + verifies (fps/ping probes, two-surface rule); Frigate consumes the streams. The old livingroomV3 unit (.82) is out_of_service_bench (records) and is NOT in the map.",
   needs=["lan"], offers=["camera-registry", "liveness-delta"],
   connectors=["probe:rtsp/ping", "delta-out"],
   inventory="inventory/09-frigate.txt + house records (camera swap 2026-12-14)"),
 dict(name="frigate", kind="drives-it", provenance="adapted",
   plain="Frigate: the house watches itself — detection, recording, alerts on the real cameras.",
   precise="Adapts tonight's captured stack for parity: OCI containers frigate:0.18.3 (note: production PC runs 0.18.3; the AIOS image line pins 0.18.4 — the composition carries tonight's 0.18.3 and names the difference) + eclipse-mosquitto:2 (loopback 1883). Config SHAPE captured in inventory/09-frigate.txt (6 cams via Pi relay, cpu detector 6 threads, person/dog/cat, record alerts/detections 14d, motion 7d, snapshots 14d). Config file itself re-provisioned-by-script from ~/frigate-pc (root disk); recordings/clips/exports under ~/frigate-pc + /mnt/storage/frigate + /mnt/storage/nvr* (mixed: home-dir state re-provisioned, /mnt/storage persists-by-placement).",
   needs=["docker", "cameras", "video", "storage"], offers=["nvr:detection", "nvr:recordings", "events:person/dog/cat"],
   connectors=["oci-containers", "mqtt", "rtsp"],
   inventory="inventory/05-docker.txt + 09-frigate.txt"),
 dict(name="home-assistant", kind="drives-it", provenance="adapted",
   plain="Home Assistant: the house's switchboard — lights, speakers, people, automations.",
   precise="Adapts tonight's stack for parity: OCI ghcr.io/home-assistant/home-assistant:stable (host network; :8123), config at ~/homeassistant/config (default_config, automations/scripts/scenes includes, George loop scripts). Config + state DB are root-disk state: re-provisioned-by-script by the install path. secrets.yaml was NOT captured (shape only: it exists) — its values provision via sops at first boot. The full default_config requirement closure gate from the final-revision gates applies to any native-module variant; the container variant carries the closure by image construction.",
   needs=["docker", "lan", "sops:ha-secrets (provisioned)"], offers=["home:control", "home:automations"],
   connectors=["oci-containers", "https:lan"],
   inventory="inventory/05-docker.txt + 10-ha.txt"),
 dict(name="music-assistant", kind="drives-it", provenance="adapted",
   plain="Music Assistant: music and announcements on the house speakers (including Mason's meds).",
   precise="OCI ghcr.io/music-assistant/server:latest (tonight). Players: kitchen_speaker_2, basement_speaker_3 (Google Cast). State (providers, players, queue) lives in the container's data on the old root — re-provisioned-by-script; provider credentials are secrets (sops-provisioned, never captured).",
   needs=["docker", "sound"], offers=["audio:announcements", "audio:music"],
   connectors=["oci-containers", "cast"],
   inventory="inventory/05-docker.txt + records (MA players, meds automations)"),
 dict(name="immich", kind="drives-it", provenance="adapted",
   plain="Immich: the family photo library — six people named, faces enrolled, Yvonne's shared album.",
   precise="Adapts tonight's captured stack for parity: OCI immich-server v3.4.2 + immich-machine-learning v3.4.2 + postgres:14-vectorchord + valkey:9 (:2283). Library at /mnt/storage/immich (persists-by-placement); the postgres data + ML cache are docker volumes on the old root — re-provisioned-by-script (volume export in the install path) or the library re-indexes, named here so the install path chooses deliberately. An upstream NixOS module exists (services.immich) — the composition stays on the captured container stack for function parity tonight; the native module is the recorded alternative.",
   needs=["docker", "storage"], offers=["photos:library", "photos:faces"],
   connectors=["oci-containers", "https:lan"],
   inventory="inventory/05-docker.txt + 06-storage.txt + records (immich rules)"),
 # ---------------- AI stack ----------------
 dict(name="seat-cpp", kind="drives-it", provenance="authored-here",
   plain="The seats: George's brains, seated by the .cpp conduit — the deep seat, the organs, the router.",
   precise="Authors the seat fabric as captured: conduit_control (~/george-lab/conduit-control) launches seats.json — george-14 production seat :11434, Gemma 3 4B organ :8080, Qwen2.5-3B partner :8081, llama router swap-pool :8090 (reason-30b/reason-7b/reporter-1b), george-chat 7B door :8091 (CPU-only, never unloads), nomic-embed :8094. Models: /mnt/storage/wave-sunday/data/models/*.gguf (persists-by-placement — 9B rollups v5, 30B-A3B, 7B, 3B, Gemma 4B/1B, 4B). Conduit binary + seats.json + george-lab code (52G, root disk): re-provisioned-by-script. GPU leg: Vulkan/ROCm on RX 6600 XT, HSA_OVERRIDE_GFX_VERSION=10.3.0. OPEN DELTAS carried honestly: george-14 seat flapping under memory pressure (records), nomic-embed crash-looping (pre-existing, left as found).",
   needs=["host-base", "storage"], offers=["seat:george-14", "seat:organs", "seat:router", "embed:nomic"],
   connectors=["systemd-user", "http:loopback", "vulkan/rocm"],
   inventory="inventory/03-units-user.txt + 15-units-detail.txt + 16-wave-gpu-apps.txt"),
 dict(name="george-loops", kind="drives-it", provenance="authored-here",
   plain="George's loops: roam, dwell, the watchers and harvesters — the resident's daily round.",
   precise="Authors the loop fleet as systemd user services + timers from the capture (~31 user timers): roam (see roam atom for the stream leg; here the loop services), sensor-ego-v3 dwell/subconscious/circadian/ear-lens/spike pipes/presence/arrival-watcher/emergency-alert, mic-watch (mic atom), held-logic compile (5 min), interaction-qa-harvest, identity-reaper, failure-watchdog, ears-watchdog, dns-collect, ha-assumption-feed, dashboard collect/semindex, hub-watch, cam-consistency-sampler, family-rhythm, transduction-rollup (daily), conduit-probe, george-bloat-check (daily), training-queue (idle-gated), waveform-parse (idle-gated). Loop values (cadences) are as captured; the LOOP-LOCKDOWN-SPEC's proposed values await Zak's red pen and are NOT silently adopted. Known failed tonight: dashboard-semindex (failed), george-loop-http (failed), nomic-embed (auto-restart loop) — carried as named deltas, not hidden.",
   needs=["seat-cpp", "dashboard"], offers=["loops:resident-fleet"],
   connectors=["systemd-user", "systemd-timers"],
   inventory="inventory/03-units-user.txt (units + timers)"),
 dict(name="roam", kind="drives-it", provenance="authored-here",
   plain="Roam: the single live truth feed — one observer, patrolling the cameras.",
   precise="roam.service (loops/roam.py) + go2rtc-roam (producer swaps per patrol hop) + roamcast (publisher for Frigate) + roam-transcribe and roam-prune timers. On a lattice change, roam surveys the new topology (glossary: Sentinel does not orchestrate; it roams and dwells).",
   needs=["video", "george-loops"], offers=["feed:live-truth", "transcription:roam-leg"],
   connectors=["systemd-user", "go2rtc"],
   inventory="inventory/03-units-user.txt + 15-units-detail.txt"),
 dict(name="dwell", kind="drives-it", provenance="authored-here",
   plain="Dwell and learn: the slow pass that turns watching into knowing the house.",
   precise="The learn leg: sensor-ego-v3 dwell tick (15 min) + subconscious pass (nightly: compression, janitor, guided delta) + circadian expectation writer + ear-lens + interaction-qa-harvest (interaction answers are top-priority ground truth) + held-logic compile. State: george-lab/sensor-ego-v3 + state dirs — re-provisioned-by-script with george-lab. Sensor Ego's own matmul rollup stays deferred (records) — not smuggled in here.",
   needs=["george-loops", "transcript"], offers=["learn:dwell", "learn:guided-delta"],
   connectors=["systemd-user", "systemd-timers"],
   inventory="inventory/03-units-user.txt + 15-units-detail.txt"),
 dict(name="transcript", kind="drives-it", provenance="authored-here",
   plain="Transcription: every heard word becomes text the system can think with.",
   precise="The transcription pipe as captured: mic segments + roam segments -> transcription legs (roam-transcribe timer: peak roam transcription; mic-watch hi/router mode via george-chat :8091). Transcripts feed the sense loop (sense-inputs atom) and dwell. Engine state rides with seat-cpp (the seats do the transcribing tonight) — no separate STT engine is seated on this host tonight; see dictation atom for the dictation-side gap.",
   needs=["mic", "seat-cpp"], offers=["text:transcripts"],
   connectors=["systemd-timers", "http:loopback"],
   inventory="inventory/03-units-user.txt"),
 dict(name="dictation", kind="drives-it", provenance="adapted",
   plain="Dictation: Zak talks, text appears — push-to-talk on the desktop.",
   precise="Tonight's function exists: voxtype.service (push-to-talk voice-to-text daemon) runs on the PC. GAP, named: voxtype has no nixpkgs package, and the AIOS image line's standing gap (no offline STT seated in-image, since bm5 P12) is the same shape — this atom adapts by wrapping whisper-cpp (nixpkgs, offline) as the composition's engine candidate and declaring voxtype as tonight's implementation to be packaged or replaced at install. Verdict: READY-WITH-NAMED-GAP until the engine leg is graded end-to-end in the rig.",
   needs=["sound", "daily-os"], offers=["text:dictation"],
   connectors=["systemd-user", "wayland"],
   inventory="inventory/03-units-user.txt (voxtype.service) + records (dictation gap)"),
 dict(name="dashboard", kind="drives-it", provenance="authored-here",
   plain="The dashboard: the system's face — every pipe, loop, seat and delta on one surface.",
   precise="dashboard-serve.service (:8099, george-lab/dashboard/serve.py) + dashboard-collect (30s) + dashboard-semindex (semantic index updater — FAILED tonight, named delta) + the gate.json state. Code re-provisioned-by-script with george-lab. The control-pipe doctrine binds: controls pipe dashboard -> Goose -> tiers/loops, graded per control (goose atom).",
   needs=["seat-cpp", "goose"], offers=["surface:dashboard"],
   connectors=["systemd-user", "http:lan"],
   inventory="inventory/03-units-user.txt + 11-george.txt"),
 dict(name="goose", kind="drives-it", provenance="upstream-wrapped",
   plain="Goose: the harness — conversation, model adapter, tool routing between the dashboard and the tiers.",
   precise="Wraps nixpkgs goose-cli (v1.63.0 staged hash-verified by the build line; nixpkgs package graded at build). Adopted 2026-12-12 as the harness leg ONLY: no ambient root, AIOS services + deterministic floor authoritative, LifeOS canonical (Goose memory at most a cache), locked config + live extension-list probe at seating (its stock posture is the opposite of the graded boundary). On tonight's PC, Goose is not in the running set (it is graded in the Debian Goose image) — carried here by Zak's adoption ruling; receipt: READY-WITH-NAMED-GAP for tonight-parity, by design not by omission.",
   needs=["seat-cpp", "mcp-rings"], offers=["harness:conversation", "harness:tool-routing"],
   connectors=["acp:stdio", "mcp"],
   inventory="GOOSE-SWAP-BUILD-20261212.md + goose-stage/"),
 dict(name="mcp-rings", kind="drives-it", provenance="authored-here",
   plain="The MCP rings: AI Core's own capability services — coding, files, memory, shell, sound, vision, voice, web.",
   precise="The 8 system services ai-mcp-{coding,files,memory,shell,sound,vision,voice,web} on loopback :9101-:9108 (code at /opt/ai-core/rings/{state,actuation,atmosphere}) + the ai-mcp-dwell user bridge unit (the bridge is replaced by the system unit at install, per its own description). /opt/ai-core is an install artifact of the AIOS line: re-provisioned-by-script in the install path. MCP here = the house Machine Capability Protocol shape (records), served as local services the tiers call.",
   needs=["host-base"], offers=["mcp:coding", "mcp:files", "mcp:memory", "mcp:shell", "mcp:sound", "mcp:vision", "mcp:voice", "mcp:web"],
   connectors=["http:loopback", "systemd"],
   inventory="inventory/02-units-system.txt + 04-ports.txt + 15-units-detail.txt"),
 dict(name="hermes", kind="drives-it", provenance="adapted",
   plain="Hermes: the frontier door — the gateway that talks to OpenRouter and the messaging platforms.",
   precise="Adapts tonight's shape: hermes-gateway-sbx.service runs the gateway inside a Docker Sandbox (~/sbx-metal-stageB/run-hermes-gateway.sh; agent code at ~/.hermes/hermes-agent) — the OpenRouter leg available at boot is a BOOT REQUIREMENT of this composition. The OpenRouter API key is a SECRET: declared here as a sops-provisioned need, provisioned at first boot, never captured, never in the image (hard rule). Gateway state (~/.local/state/hermes) + agent code: re-provisioned-by-script. hermes-backup timer (02:00) rides the backup-update atom. The non-sandbox hermes-gateway.service exists but is inactive tonight — the sbx form is the carried one.",
   needs=["vm-practice", "sops:openrouter-api-key (provisioned at first boot)"], offers=["frontier:openrouter", "frontier:messaging"],
   connectors=["systemd-user", "https:wan", "sbx"],
   inventory="inventory/03-units-user.txt + 12-envnames.txt + 15-units-detail.txt"),
 dict(name="test-link", kind="drives-it", provenance="authored-here",
   plain="The Muse door: a test-only, key-only path that wakes when Muse first reaches for the machine.",
   precise="Authors the Muse Test Link as a boot service (BOOT REQUIREMENT): toggle default ON in test builds, absent on production stamps; waits for network + Tailscale Running, verifies key-only sshd, serves the ready endpoint bound to the tailnet IPv4 only (no wildcard path); Muse's first reach triggers Zak's per-address approval in the Muse app. As built by the line: single stdlib test-link.py + aicore-test-link CLI; the dashboard toggle pipes (graded in the Goose build's control-pipe walk).",
   needs=["ssh", "tailscale"], offers=["door:muse-test-link"],
   connectors=["systemd", "https:tailnet-only"],
   inventory="records: Muse Test Link (GLOSSARY + ai-core topic)"),
 dict(name="delta-loop", kind="drives-it", provenance="authored-here",
   plain="Deltas: every failure and change, written down — the survival record and the upgrade list.",
   precise="The delta stream as captured: failure-watchdog (ledger sweep + digest), transduction-rollup (daily evolution ledger, receipts only), held-logic compile, identity-reaper. Fails -> deltas -> upgrade list (2026-12-02 doctrine). Delta/state files live in george-lab state (root disk) — re-provisioned-by-script; new deltas accrue from first boot. This atom is the sense loop's memory leg as much as the ledger's.",
   needs=["george-loops"], offers=["deltas:stream", "deltas:ledger"],
   connectors=["systemd-timers", "filesystem"],
   inventory="inventory/03-units-user.txt"),
 dict(name="sense-inputs", kind="drives-it", provenance="authored-here",
   plain="Sense inputs: transcripts, snapshots, audio spikes — the raw material the downtime sense loop reads.",
   precise="The collectors per the glossary definition of Sense: spike pipes (sensor-ego-v3-spike-pipe ear anomalies, eye-spike-pipe sight anomalies -> state/spike_stream.jsonl), presence daemon (input/door/net witnesses), arrival-watcher (clip-delta), emergency-alert (slaps.jsonl -> Telegram), cam-consistency-sampler, dns-collect (Pi-hole DNS archive pull — the DNS-evidence leg), ha-assumption-feed (HA state changes as assumptions that chase data). The sense loop itself (story formation + outreach testing) runs in the nightly window per LOOP-LOCKDOWN-SPEC — proposed values await Zak's red pen; this atom carries the INPUT side, which exists tonight.",
   needs=["mic", "cameras", "transcript", "home-assistant"], offers=["sense:spike-stream", "sense:presence", "sense:assumptions"],
   connectors=["systemd-user", "filesystem:jsonl"],
   inventory="inventory/03-units-user.txt"),
 dict(name="vm-practice", kind="drives-it", provenance="adapted",
   plain="VM practice: sandboxes and guest VMs — where the system experiments without touching itself.",
   precise="Adapts tonight's practice fabric: Docker Sandboxes (sbx daemon live on loopback; the hermes sandbox runs here) + ~/george-lab/sbx-kits + the libvirt/qemu guest practice (archlab-class guests on the build line). Experiments are composition-level (registry doctrine): an experiment is a flake in a VM composition, removed by editing the list — this atom provides the rooms, never the base. State: sandbox images in containerd (root disk) — re-provisioned; kits ride with george-lab.",
   needs=["docker"], offers=["practice:sbx", "practice:guests"],
   connectors=["systemd-user", "docker"],
   inventory="inventory/04-ports.txt (sbx) + 03-units-user.txt (hermes-gateway-sbx)"),
 dict(name="backup-update", kind="drives-it", provenance="adapted",
   plain="Backup and updates: the nightly window, the announced reboot, the way back.",
   precise="Adapts the D-3 design (graded on the AIOS line): owner-set update/reboot window (default 03:30), reboot announcer 2h ahead (tiers + toast), kernel/package updates in-window; backups: hermes-backup (02:00 timer), Sims 4 byte-exact backup precedent, /mnt/storage/backups persists-by-placement. On NixOS the snapshot leg is native (snapper/btrfs) replacing limine-snapper-sync. The announcer reads the single kernel-update-state record (the 2026-12-13 mismatch is a named defect this atom's design closes).",
   needs=["host-base", "storage"], offers=["backup:nightly", "update:windowed", "reboot:announced"],
   connectors=["systemd-timers", "sops:none"],
   inventory="inventory/03-units-user.txt (timers) + records D-3"),
 dict(name="wave-sunday", kind="drives-it", provenance="authored-here",
   plain="wave-sunday: the dweller/organ stack — LIVE PRODUCTION, the wave harness's home.",
   precise="dweller.service (resident wrapper for the wave harness, ~/wave-sunday -> /mnt/storage/wave-sunday) + relay.service (Wave L2 relay :8095: queue, progress, fidelity gate; REASON_BASE_URL :8090, CHAT_BASE_URL :8080). Code + data live on /mnt/storage/wave-sunday — persists-by-placement, byte-exact relocation verified 2026-12-14. PRODUCTION PROTECTION: this atom's services are never stopped, restarted, or starved by build work; the compile runs niced around them.",
   needs=["seat-cpp", "storage"], offers=["wave:dweller", "wave:relay"],
   connectors=["systemd-user", "http:loopback"],
   inventory="inventory/03-units-user.txt + 15-units-detail.txt + 16-wave-gpu-apps.txt"),
 dict(name="sensor-ego", kind="declares-and-verifies", provenance="authored-here",
   plain="Sensor Ego (Sentinel): the resident watcher on the Pi — declared here, driven by its own node's composition.",
   precise="The Pi 5 node (raspberrypi, 100.87.222.7 / LAN 192.168.68.97) hosts the mediamtx camera relay + the ear/eye periphery the PC-side sensor-ego-v3 services consume. This PC composition DECLARES the node's expected shape and verifies its endpoints (relay paths, spike sources); the Pi's own flakes belong to the Pi node's registry (sibling composition, same atom language). George/Sensor Ego orientation doctrine (records) binds the relationship, not this atom's config.",
   needs=["lan", "tailscale"], offers=["node:pi5-declared", "relay:cameras"],
   connectors=["probe:rtsp/http", "delta-out"],
   inventory="house records (Sensor Ego) + inventory/09-frigate.txt (relay paths)"),
]

MODULE_SNIPPETS = {
  # name -> (imports_upstream_module_path or None, config body)
  "tailscale": ("nixos/modules/services/networking/tailscale.nix",
    "  services.tailscale.enable = true;\n  services.tailscale.useRoutingFeatures = \"none\";\n  # Auth key: sops-provisioned at first boot (see composition secrets module).\n"),
  "ssh": ("nixos/modules/services/networking/openssh.nix",
    "  services.openssh = { enable = true; settings.PasswordAuthentication = false; settings.KbdInteractiveAuthentication = false; };\n"),
  "immich": (None, "  # Parity: captured OCI stack is wired in the composition containers module.\n  aicore.blocks.immich.stack = \"oci-captured\";\n"),
  "home-assistant": (None, "  aicore.blocks.home-assistant.stack = \"oci-captured\";\n"),
  "frigate": (None, "  aicore.blocks.frigate.stack = \"oci-captured\";\n"),
  "music-assistant": (None, "  aicore.blocks.music-assistant.stack = \"oci-captured\";\n"),
  "docker": ("nixos/modules/virtualisation/docker.nix",
    "  virtualisation.docker.enable = true;\n  virtualisation.oci-containers.backend = \"docker\";\n"),
  "sound": ("nixos/modules/services/desktops/pipewire/pipewire.nix",
    "  services.pipewire = { enable = true; alsa.enable = true; pulse.enable = true; };\n  services.pipewire.wireplumber.enable = true;\n"),
  "print": ("nixos/modules/services/printing/cupsd.nix",
    "  services.printing.enable = true;\n"),
  "steam": ("nixos/modules/programs/steam.nix",
    "  programs.steam.enable = true;\n"),
  "brave": (None, "  environment.systemPackages = [ pkgs.brave ];\n"),
  "obs": (None, "  environment.systemPackages = [ pkgs.obs-studio ];\n"),
  "screenshot": (None, "  environment.systemPackages = [ pkgs.grim pkgs.slurp pkgs.swappy ];\n"),
  "wake-on-lan": (None, "  environment.systemPackages = [ pkgs.wol pkgs.ethtool ];\n"),
  "game-stream": (None, "  environment.systemPackages = [ pkgs.sunshine pkgs.moonlight-qt ];\n"),
  "dictation": (None, "  environment.systemPackages = [ pkgs.whisper-cpp ];\n"),
  "goose": (None, "  environment.systemPackages = [ pkgs.goose-cli ];\n"),
  "bitwarden": ("nixos/modules/services/security/vaultwarden.nix",
    "  environment.systemPackages = [ pkgs.bitwarden-desktop ];\n  # services.vaultwarden.enable stays false until the composition seats it (not a tonight-function).\n"),
}

CATEGORY = {
 "host-base":"foundation","storage":"foundation","docker":"foundation","ssh":"foundation","backup-update":"foundation",
 "lan":"network","tailscale":"network","dns-path":"network","failover":"network","home-link":"network","wake-on-lan":"network",
 "cameras":"devices","sensor-ego":"devices","mic":"devices","video":"devices",
 "frigate":"services","home-assistant":"services","immich":"services","music-assistant":"services","files":"services","print":"services","surfshark":"services","bitwarden":"services",
 "seat-cpp":"tiers","goose":"tiers","hermes":"tiers","mcp-rings":"tiers","dashboard":"tiers","test-link":"tiers",
 "george-loops":"loops","roam":"loops","dwell":"loops","transcript":"loops","delta-loop":"loops","sense-inputs":"loops","wave-sunday":"loops","vm-practice":"loops",
 "daily-os":"daily","brave":"daily","steam":"daily","game-stream":"daily","obs":"daily","screenshot":"daily","sound":"daily","dictation":"daily",
}
CATEGORY_TITLES = {
 "foundation":"Foundation — the floor","network":"Network & paths","devices":"Devices",
 "services":"Services","tiers":"Tiers & models","loops":"Loops","daily":"Daily apps",
 "tasks":"Tasks — named operations","knowledge":"Knowledge — SOPs & explainers",
}

def esc(s): return s.replace("\\", "\\\\").replace('"', '\\"').replace("${", "\\${")

def main():
    os.makedirs(f"{ROOT}/atoms", exist_ok=True)
    registry_entries = []
    for a in ATOMS:
        name = a["name"]; d = f"{ROOT}/atoms/{name}"; os.makedirs(d, exist_ok=True)
        _up = MODULE_SNIPPETS.get(name, (None, ""))[0]
        manifest = {
          "name": name, "kind": a["kind"], "category": CATEGORY[name],
          "provenance": a["provenance"],
          "upstreamModule": _up,
          "purpose": {"plain": a["plain"], "precise": a["precise"]},
          "needs": a["needs"], "offers": a["offers"], "connectors": a["connectors"],
          "inventorySource": a["inventory"],
          "blockTest": "four-part: pipe, state read, receipt, surface (GLOSSARY: Atoms / crystal lattice)",
        }
        with open(f"{d}/manifest.json", "w") as f: json.dump(manifest, f, indent=2); f.write("\n")
        up, cfg = MODULE_SNIPPETS.get(name, (None, f"  aicore.blocks.{name}.present = true;\n"))
        # NOTE: no `imports` of the upstream module file: NixOS always evaluates
        # with the full nixpkgs module list, so setting its options is enough.
        # The upstream module path is recorded in the manifest as provenance.
        module = ("{ lib, pkgs, ... }:\n{\n" +
          f"  options.aicore.blocks.{name} = {{\n"
          f"    present = lib.mkOption {{ type = lib.types.bool; default = true; }};\n"
          f"    stack = lib.mkOption {{ type = lib.types.str; default = \"native\"; }};\n  }};\n"
          "  config = {\n" + cfg + "  };\n}\n")
        with open(f"{d}/module.nix", "w") as f: f.write(module)
        flake = textwrap.dedent(f'''\
        {{
          description = "aicore block: {name} — {esc(a["plain"])}";
          inputs.nixpkgs.url = "{NP}";
          outputs = {{ self, nixpkgs }}:
            let
              system = "x86_64-linux";
              pkgs = nixpkgs.legacyPackages.${{system}};
              manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
            in {{
              lib.manifest = manifest;
              nixosModules.default = import ./module.nix;
              packages.${{system}} = {{
                default = self.packages.${{system}}.block;
                block = pkgs.runCommand "aicore-block-{name}" {{}} ''
                  mkdir -p $out/share/aicore-blocks/{name}
                  cp ${{./manifest.json}} $out/share/aicore-blocks/{name}/manifest.json
                  cp ${{./module.nix}} $out/share/aicore-blocks/{name}/module.nix
                '';
              }};
              checks.${{system}} = {{
                manifest-shape = pkgs.runCommand "check-manifest-{name}" {{}} ''
                  ${{pkgs.python3}}/bin/python3 -c "
                  import json,sys
                  m=json.load(open('${{./manifest.json}}'))
                  for k in ['name','kind','provenance','purpose','needs','offers','connectors']:
                      assert k in m, 'missing '+k
                  assert m['kind'] in ('drives-it','declares-and-verifies')
                  assert m['name']=='{name}'
                  print('manifest ok')
                  " | tee $out
                '';
                module-composes =
                  let
                    sys = nixpkgs.lib.nixosSystem {{
                      inherit system;
                      modules = [
                        self.nixosModules.default
                        {{ nixpkgs.hostPlatform = "x86_64-linux"; }}
                        # minimal host stub so the bare system is bootable-shaped
                        {{ fileSystems."/" = {{ device = "/dev/vda"; fsType = "ext4"; }};
                           boot.loader.systemd-boot.enable = true; }}
                      ];
                    }};
                  in pkgs.writeText "module-composes-{name}" sys.config.system.build.toplevel.drvPath;
              }};
            }};
        }}
        ''')
        with open(f"{d}/flake.nix", "w") as f: f.write(flake)
        registry_entries.append(a)
    # registry.nix + FLAKE-REGISTRY.md are rendered from the manifests on disk
    # by tools/render_registry.py (single source: the manifests themselves).
    print(f"generated {len(registry_entries)} atoms")

if __name__ == "__main__":
    main()
