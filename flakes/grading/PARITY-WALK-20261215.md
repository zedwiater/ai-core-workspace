# Parity Walk — Flake OS VM Staging (2026-12-15, ~01:42–02:50 ET)

Zak's order (main chat 2026-12-15 01:42 ET): OS VM-ready on the PC for his
morning test, then ready for full bare metal. Quality bar (01:45 ET):
structured as outlined tonight (§§13–15c), as close to bare-metal function
as the guest allows, no our-layer jank unnamed. Finish line moved to
07:00–08:00 ET (01:54 ET) — the room was spent on receipts, per his
instruction.

## The staging

- Guest: `nixosConfigurations.vm` (build.vm, KVM, 8 GiB / 4 vCPU — the
  laptop-profile rig shape) running in the `aicore-rig` container on the
  PC, from the final tree (see fixes below). Hostname `aicore-vm`,
  layout `standard`. **Left running.**
- State provisioned into the guest from the PC per INSTALL.md §2's VM
  analog (the install path's re-provision step, done by hand here):
  `~/george-lab/{dashboard,conduit-control,loops}`, `~/george-lab/
  sensor-ego-v3` (source tree), `~/wave-sunday/{harness,relay}`,
  `/opt/ai-core` (the rings), `~/llama.cpp/build/bin`, and two GGUFs at
  their production paths (birth-3b → `/mnt/storage/birth-kit/ckpt-3b/`,
  Qwen3.5-4B → `~/wave-sunday/data/models/…`), all hash- or size-verified.
- Staging-only placements, named: dummy sops env files in the guest's
  `/run/secrets` (`frigate-env`, `immich-env` — on metal these are Zak's
  sops step, INSTALL.md §3); a placeholder `~/george-lab/.ha_token`
  (the real token is a house credential and was NOT copied); a minimal
  Frigate config (one dead RTSP camera) and a minimal mosquitto.conf —
  the house configs are state and were not copied into a test guest;
  guest-local seat-table host entries (`aicore-vm`) for the two lit
  seats — the conduit's host guard working as designed (see below).

## Access path for Zak's test (all verified from the PC)

- **Dashboard: http://localhost:18099** in the PC browser (a socat
  bridge on the PC host → rig → guest :8099; verified 200, real
  dashboard, ~0.2 s). If the bridge process dies the URL dies with it;
  the guest keeps running regardless.
- **Shell:** `docker exec -it aicore-rig ssh -i /tmp/staging-key -p 2222
  dezritawre@localhost` (staging keypair made for this rig; private half
  also at `~/.ssh/aicore-vm-staging` on the PC; the guest's root console
  password is the rig-only `rig`).
- Why not a plain network forward: qemu slirp hostfwd accepts
  container-loopback connections but silently stalls host-originated
  ones in this setup (TCP completes, data never flows — observed over
  60 s). The bridge routes around it via `ssh -W` over the exec path.
  Named, not hidden.

## Tree fixes landed during the walk (our layer, all in the PC tree + VM copy, md5-matched)

The walk's first cold boot failed in five distinct our-layer ways. All
five are fixed in the tree, and the guest above runs the fixed tree:

1. **`modules/george.nix` — `py = "/usr/bin/python3"`** (a distro-ism
   ported from the Omarchy units; NixOS has no such path). Every
   python unit in the fleet died 203/EXEC. → `${pkgs.python3}/bin/
   python3` (the pattern test-link.nix already used).
2. **`modules/george.nix` — MCP ring map wrong for 4 of 9 rings.**
   files/sound/vision/voice pointed at rings where their scripts don't
   exist. Verified against the live `/opt/ai-core` tree and corrected:
   state={coding,memory}, actuation={files,shell},
   atmosphere={dwell,sound,vision,voice,web}.
3. **`modules/george.nix` — `programs.nix-ld` + `vulkan-loader`.**
   The fleet's compiled legs (conduit_control, llama-server) are
   foreign dynamically-linked binaries; NixOS's stub-ld refused them
   outright. nix-ld is the OS-level answer; the loader lib is needed
   because the PC's llama.cpp build links Vulkan.
4. **`modules/george.nix` — `pkgs.ffmpeg` + unit `path` for roam/
   dweller/relay.** NixOS generates units with a restricted PATH
   (coreutils/grep/sed/systemd only); roam shells out to `ffmpeg` and
   died ENOENT at runtime despite ffmpeg being installed. Units that
   shell out must declare `path`.
5. **`modules/containers.nix` — the stacks had no shared network.**
   Docker's embedded DNS only resolves names on user-defined networks;
   on the default bridge immich-server died `EAI_AGAIN immich-postgres`
   permanently and frigate could not resolve `frigate-mosquitto`.
   → all six name-addressed containers on a new `aicore-net`, created
   by a boot oneshot, units ordered after it. (Also: the oneshot
   references docker via the system profile path — interpolating
   `${pkgs.docker}` trips this channel's insecure-package gate on
   docker-28.5.2.)
6. **`hosts/vm.nix` (rig-only) — dashboard hostfwd 18099** added for
   the test access path.

Final tree hashes: george.nix `0249e44e…`, containers.nix `2c2362aa…`,
vm.nix `1b41628c…` (identical in the VM tree and the PC tree).

## Parity table — function → tonight's PC → guest → verdict

| Function | PC tonight | Guest | Verdict |
|---|---|---|---|
| Boot → login | boots to desktop/session | cold boot to login ~55 s, every boot of the final tree | PASS |
| Dashboard first screen | :8099, "AI Core — System Dashboard" | :8099, same title, 10,553 B, HTTP 200; via PC browser at localhost:18099 | PASS |
| User dezritawre + key-only SSH | key-only, fleet keys | `passwordauthentication no`, `permitrootlogin prohibit-password`; key login verified | PASS |
| George seat (deep, :11434) | george-14-cpp, 9B rollup, health ok | NOT lit: its GGUF (5.6 G) + ollama-class state not provisioned; guest RAM 8 G. Unit present, fails on missing state | NAMED GAP (state + guest size) |
| Chat seat (:8091) | birth-3b via conduit | ACTIVE, health ok, real completion returned ("CHAT SEAT ALIVE (router, no model)" — the birth-3b persona) | PASS |
| Qwen seat (:8081) | Qwen3.5-4B via conduit | ACTIVE, health ok, real completion returned | PASS |
| Other seats (gemma, router) | running | models/router state not provisioned (wave-sunday data tree + models.ini) | NAMED GAP (state) |
| Conduit (cpp) itself | launches seats, host guard | RUNS under nix-ld; host guard REFUSED cross-host launches until the guest seat table named this host — the guard working as designed | PASS (behavior = production's) |
| Seat runtime provenance | PC llama.cpp dev builds (0.8.0-dev b519 + cafe fork) | nixpkgs llama-cpp 6981 REJECTED both production GGUFs (unknown arch `qwen35`; tensor-bounds strictness on birth-3b). Guest seats run the PC's own build, carried as state with its glibc 2.43 bundle (`~/llama.cpp/compat`) — the PC build needs GLIBC_2.43, this base has 2.40 | PASS-WITH-MECHANISM (see ledger L3) |
| Ask / one-bar | "17 plus 25" → 42 via floor, 0.0 s | "17 plus 25" → **42** via quick tier (george-chat) in 2.3 s, with the honest note "deep seat is down, fell back to quick tier" — the tier logic working as shipped | PASS (degraded exactly as designed) |
| Ask: quick-action catches | deterministic router catches in-process | "system status" fell through to the quick tier's soft reply instead of a deterministic catch — the catch table is packet/state-shaped and the guest's state is partial | PARTIAL (state) |
| Semantic index leg | served by the embed/index service (PC's nomic-embed is the known crash-looping delta) | connection refused — no embed service seated in the guest | NAMED GAP (same leg that is a standing delta on the PC) |
| Dashboard surfaces live state | live | dashboard serves with live guest state (units/containers/seats it can see); HA-dependent lanes carry the placeholder token and will 401 against the guest's fresh HA — named in the guest, not smoothed | PASS-WITH-NAMED-LIMIT |
| Frigate | 0.18.3, recording, UI :8971 (HTTPS) | container healthy, UI **200 over HTTPS** (plain HTTP gets nginx 400 "sent to HTTPS port" — byte-identical on production, upstream behavior), MQTT name resolution proven from inside the container; NO real cameras (guest NAT + configs are state) → records nothing | PASS (declares/verifies shape; camera leg = named gap) |
| Home Assistant | :8123, house config | :8123 → 302, fresh-instance onboarding shape (house config is re-provision state) | PASS (fresh-install shape) |
| Immich | :2283, house library | server **healthy**, `/api/server/ping` → pong, UI 200, fresh DB on dummy env (library is /mnt/storage state, not copied) | PASS (fresh-install shape) |
| Music Assistant + mosquitto + redis + ML | up | all up; mosquitto needed its config (state) — minimal staging config written | PASS |
| MCP rings (:9101–:9109) | 8 rings + dwell bridge up | **all 8 active + dwell bridge active**, loopback ports listening (after fix 2) | PASS |
| Roam / dwell / sensor-ego | running | roam ACTIVE (after fixes 1+4), sensor-ego-v3-dwell ACTIVE, ai-mcp-dwell ACTIVE | PASS |
| Mic-watch | running (hermes venv python) | fails: `~/.hermes` tree not provisioned | NAMED GAP (state) |
| Hermes gateway | active (OpenRouter leg) | fails: needs `~/sbx-metal-stageB`, `~/.hermes`, a real OpenRouter key (secret — Zak's hands), and Docker Sandbox nesting in a guest | NAMED GAP (state + secret + nesting) |
| Dweller / relay (wave-sunday) | active | fail: wave `.venv` (24 G) + production data not provisioned into a 40 G test guest | NAMED GAP (state, by size) |
| Timer fleet | ~35 user timers active | the 6 image-defined timers are present/enabled but REFUSE to start — "unit dashboard-collect.service to trigger not loaded": their .service legs are home re-provision state, absent in the guest. On metal they arrive with INSTALL.md §2 | NAMED GAP (state; mechanism verbatim from systemd) |
| Task flake by name | — (new surface) | `nix run /etc/aicore/flakes#task-health` runs and returns an honest DEGRADED receipt naming exactly the unprovisioned legs (george-14, hermes, dweller) | PASS |
| Layout switch (furniture) | — (new surface) | task-layout --test both directions, graded on independent state reads: → deep-work: marker flips, containers reduce to frigate + mosquitto ONLY; → standard: marker back, all 8 containers return. Switch tail exits 4 both ways (tailscaled-autoconnect timeout propagating — placeholder secrets, below) | PASS (state reads; tail named) |
| Test Link door | worked on metal Dec 13–14 | service ACTIVE in the guest; endpoint waits for a tailnet that isn't logged in (REPLACE-ME auth key) — the door behaving as designed | PASS-WITH-NAMED-GAP (secret is Zak's hands) |
| Tailscale leg | PC is a tailnet node | tailscaled active, **Logged out**; autoconnect times out on the placeholder key | NAMED GAP (secret, by design) |
| Dictation | voxtype on PC (unpackaged) | nothing seated — the atom's own manifest carries the gap verbatim (voxtype has no nixpkgs package; whisper-cpp is the declared candidate; READY-WITH-NAMED-GAP) | NAMED GAP (the standing gap, honestly carried) |
| GPU / display / audio | ROCm GPU, desktop, sound | guest is graphics=false, no GPU passthrough in the rig shape: no display leg, no ROCm, seats run CPU (`--n-gpu-layers 0` in the conduit's own flags) | GUEST-DEGRADED (named; bare metal is the grade for these legs) |

## Structure rows — tonight's record (§§13–15c) vs this staging

| Element | State in the staging |
|---|---|
| §13 thesis (flakes leave hardware free; hex report to the lowest rung; shorthand deltas) | PRESENT-IN-SHADOW-ONLY: staged in the repo (`shadow/truth-bomb-20261215/`, local commits, no push) — spec and codec code, not running behavior in this image |
| §13c eq321 (EQ questions; ~30 s thinking form; silence = delta) | SHADOW-SPEC ONLY: EQ321-SPEC.md filed with its un-shadow conditions; deliberately NOT wired (a leg + Zak's word required) |
| §14 cascade (task-specialized model flakes, multidirectional dispersion) | NOT BUILT — experiment candidate, ungraded framing. The substrate it needs (fast flake switches = layouts, below) is the part this staging proves |
| §14b resident sensory leg (small models always-on, presence-gated, roam/dwell as trigger layer) | PARTIALLY EMBODIED: roam + dwell + sensor-ego run resident in the guest and report; presence-gating via roam's network check exists in the PC's roam, not re-graded in the guest |
| §15 big model LAST | EMBODIED IN MINIATURE: the Ask path fell back floor→quick tier with the deep seat down and said so — invoke-order discipline is the shipped dashboard's, and it behaved that way here |
| §15 router (arbiter; plugs to reboot/rollback; predictive maintenance) | NOT IN THIS IMAGE: per main chat's record the router was built/graded separately tonight (8/8, Frigate plugs refused in code) behind the staging; integration held for Zak's word, live-systemd grade still owed. This image's arbiter is systemd + the layout system only |
| §15b fresh flake cycle (failed logic restored by cycling a fresh flake) | EMBODIED AT COMPOSITION LEVEL: the experiment cycle (add→remove→base identical) and this walk's own rebuild→reboot cycles are the mechanism; per-component runtime cycling awaits the router integration |
| §15b router's second job (web/quick-action executor, parallel lane) | PARTIALLY EMBODIED: the shipped one-bar lanes (router catches + seat + web fallback) run in the dashboard; the parallel-lane form is the router build's, not this image's |
| §15c input grammar (index-first default; George/system/web first-word routes; smart-apps-first presentation) | NOT IN THIS IMAGE: the guest dashboard is the shipped finalrev bar (floor → index → … → web). The grammar is spec'd in §15c, awaiting its build order |
| §12 Furniture Property (layouts as registry objects) | EMBODIED + GRADED in the guest (see parity row) — the one §-element this staging fully proves |

## Layer-attribution ledger

**Our-layer defects found by this walk and FIXED in the tree (Zak
should not meet them at 6am):** the five fixes above (python path,
ring map, nix-ld, ffmpeg/unit PATH, container network). Each was
invisible to the atom-level grading the build ran — they only exist
where units meet a real boot, which is what a parity walk is for.

**Our-layer gaps named, not fixed (staging scope, not tree defects):**
every NAMED GAP row above is a state/secret/size leg the design
deliberately carries outside the image (INSTALL.md §2/§3) — the guest
received a subset. The timer fleet's refusal is the sharpest: the
image ships timers whose services are state; coherent on metal after
re-provision, inert in a bare guest.

**Upstream behaviors (acceptable only because they match the original):**
- Frigate :8971 plain-HTTP 400 "sent to HTTPS port" — identical
  response from production's own Frigate 0.18 tonight.
- switch-to-configuration `--test` exiting 4 in its tail — NixOS +
  the rig's synthetic boot layout + the placeholder-secrets
  tailscaled-autoconnect failure propagating; the layout state reads
  are the grade (same shape PUSH-HARD recorded).
- llama.cpp loader differences (nixpkgs 6981 vs the PC's dev builds) —
  each build behaves as its authors made it; the OS answer is to carry
  the production runtime as state (done in the guest) or package the
  fork (a future tree decision, Zak's call).

**Anomaly flagged for follow-up (unresolved, two candidate layers):**
the birth-3b GGUF on the PC's /mnt/storage hashed to two different
values across the night (3bae9a73… on first read, 1004f23e… on all
later reads), and the copy streamed from the first-read bytes failed
the loader's bounds check while the later-read copy loads. Either the
PC's storage served torn bytes early in the night, or my access path
(tsproxy relay — it has a known large-transfer history) corrupted one
direction of one transfer. The guest now holds the verified-loadable
copy (hash-matched, seat-proven). Worth a disk-health look at
/mnt/storage when convenient; production's own seat loads its copy
fine tonight.

## Production closeout (the PC was never stopped in this run)

Verified at 02:42 ET, after all staging work: dashboard :8099 → 200;
seat :11434 → {"status":"ok"}; george-14-cpp, dweller,
dashboard-serve, hermes-gateway-sbx all active; **Frigate recording —
171 fresh segments in the preceding 8 minutes** (basement_pan live);
load average settling (2.9/4.8/7.0, down from ~10 at staging start).
No production unit or container was stopped, masked, or reconfigured
at any point in this run; the staging lived entirely inside the rig
container and the guest disk image.
