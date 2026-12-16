# TRANSLATOR — AI Core, whole branch, in plain language

_Refreshed 2026-12-10 for the Phase 7 push (branch
`cpp-base-20261122`). This file is the translator layer for the whole
repo: a PLAIN rendering a human can read cold, then a PRECISE index
mapping each plain claim to the code or record that carries it. An
outside human or AI can start from either layer and reach the same
understanding. Terms are used exactly as defined in the stack
glossary (Receipt, Tier, Floor DNA, Pipe / door, Red pen, Translator
pass, AI Core as OS base)._

## Plain layer

AI Core turns a plain Linux computer into a household machine that
measures itself honestly, answers the everyday questions with fast
scripts, seats a local AI model only where the hardware can carry
one, and says "I can't" instead of inventing when nothing can answer.
Since the 2026-12-03 release note, the system grew from four tested
shapes into a full operating system on two bases, and every claim
below is tied to a receipt — a test record, a boot log, a hash — not
to intention.

**The shapes, as they now stand:**

1. **No screen at all (the CLI distro).** For a spare box in a
   closet. It greets the machine, censuses what the hardware can and
   cannot do, answers the predictable questions in a few dozen
   milliseconds from scripts alone, fails soft and honest outside
   that map, and serves a tiny status page. Unchanged since Dec 3
   and still passing.

2. **The calm family base (Debian 13, headless).** The same system
   as a bootable live/install image. The install chain is now proven
   end to end — this was the Dec 3 note's biggest open item. A
   fully unattended, pre-seeded install completes on both BIOS and
   UEFI machines, and the installed system boots under Secure Boot
   through Debian's signed shim. The fix that closed it is small and
   instructive: the two GRUB bootloader flavours fight if they share
   one package pool, so the installer pool is split in two and the
   live image itself carries neither.

3. **The live desktop (Debian browsermode, four generations).** The
   same Debian image grown into something you can sit down at: a
   browser showing the dashboard as the desktop. Generation two
   added the hardware firmware the first laptop boot proved missing
   (Wi-Fi, graphics, Bluetooth, sound firmware), a real panel and
   tray, brightness and volume on the laptop's own keys, and the
   Herdr window (see below) riding inside the image. Generation
   three added the sound card's profile layer so volume finds real
   speakers, a camera app, an always-seated small AI model (a
   half-billion-parameter one — the laptop floor still gets a seat,
   sized to what the hardware carries), Tailscale set up by default
   at the greeter, kernel updates that apply themselves in the
   background, and a first-boot test that fires the system's loops
   and records whether they actually populated. Generation four put
   the real dashboard interface in the image, root-caused a sound
   failure to a kernel flag the builds had been shipping (removed),
   and made the crawl size a model against the hardware *before*
   indexing anything. Zak has booted these on his real laptop; the
   camera passes on metal, and the speaker path on that laptop's
   exact sound hardware is the one verdict still owed by metal, not
   by the test rig.

4. **The home base (Arch, full package).** The primary base is now
   a complete installable OS, not just a layer: an Arch install
   image that installs to a blank disk and boots into a working AI
   Core system — dashboard as the first screen, the AI seat active,
   the SSH door working — verified twice end to end in the test
   rig. It carries the same layer logic as Debian (census, floor,
   greeter, headroom grading, first-boot test, kernel-update state,
   auto-update timers) in its own tree, plus the desktop (greetd,
   Hyprland, a Quickshell shell) and its own installer. A metal
   boot is still owed; the rig is the receipt so far, and the
   record says so.

5. **The window you work in (Herdr harness).** Herdr is the pane
   host that encases the command-line surfaces: a ten-tab window —
   Overview, Crawl, Agent Work, Pipes & Loops, Tiers & Seats,
   Metrics, Telemetry, VMs, Deltas, Gate — reading the system's own
   live state. It ships inside the Debian image and is seeded into
   the user's home at first boot by the greeter. It is a window,
   not the privilege source: the privileges are baked in at install
   (see the layer, below), and the owner's holds — his sudo hand,
   his red pen — are locks inside that map, held but visible.

6. **The layer (shared by every shape).** One code lineage does
   the work everywhere: a census that grades the machine into
   tiers, a greeter that does intake, a script floor that answers
   the predictable asks, a reality record refreshed from live state
   so the system's self-facts cannot go stale, and a dashboard
   whose network bind now defaults to this machine only (loopback)
   unless the owner deliberately opens it. Every daily function is
   installed by a four-part test — backend pipe, state read,
   receipt, dashboard surface — or it is not called installed.

7. **The engine room (`source/`).** The original AI Core core:
   the router and loop, the floor, census, models and seats, the
   pipes, the dwell and learning loops, and the guidance corpus —
   the stripped, carry-along handbook that lets a future user and
   their own AI rebuild the useful parts with no frontier AI to
   ask. The C++ conduit experiment (`cpp-conduit/`) keeps its own
   translator beside its code.

**Honest gaps, named the same way as in Dec 3:**

- The Arch full package is rig-verified, not yet metal-booted.
- The Debian speaker fix is rig-verified; that laptop's exact
  sound path is a metal-only verdict.
- The interactive (non-pre-seeded) Debian install has not been
  hand-walked; the proven path is the unattended one.
- A capable autonomous local AI (the "Scenario 1" seat) is still
  in development. What ships is the honest floor: scripts, records,
  web search, and small seated models with a patience gradient —
  quick answers in seconds, thoughtful ones slower with progress
  shown. No aptitude parity with a frontier model is claimed.
- The Docker Sandboxes agent-separation line (each agent in its
  own microVM, credentials proxied, never raw) is proven on the
  house systems and documented in the house SOP; it is operational
  machinery, not part of this repo's tree.
- There are no ARM (Raspberry Pi) artifacts in this release; every
  image is x86_64.
- The spec's numeric thresholds (latencies, tier cut-offs) remain
  PROPOSED until Zak's red pen settles them.

**The gate:** this push is Phase 7's last condition. The seven-day
soak completed 2026-12-09 and was closed by Zak's ruling on
2026-12-10 ("Close counts") — the one dashboard-caused fault inside
the window (a crash on a malformed Ask payload, fixed the same
hour) stands on the record and does not restart the clock, by his
call. The gate itself lives as data in the dashboard
(`gate.json`, edited through its own change desk), so the gate's
state is itself a receipt, not a claim in a chat log.

## Precise layer — plain claim → code / record

| Plain claim | Where it lives / where it is proven |
|---|---|
| "CLI distro: greeter, honest floor, tiny status page" | `release/cli/` (`greeter.py`, `floor_runner.py`, `cli_index.py`, `dashboard_headless.py`, `install-cli.sh`, 2 systemd units); segment translator `release/cli/TRANSLATOR.md` |
| "The shared layer: census, floor, greeter, reality record, dashboard" | `release/common/aicore-layer/libexec/` (`census.py`, `floor.py`, `greeter.sh`, `reality.py`, `dashboard.py`); privilege map `release/common/aicore-layer/polkit/49-aicore.rules` + `sudoers/aicore`; units `release/common/aicore-layer/systemd/` |
| "Dashboard binds loopback by default" | `release/common/aicore-layer/libexec/dashboard.py` — `AICORE_DASHBOARD_BIND`, default `127.0.0.1` (commit `0dd1e3c`); same patch carried in both Debian trees' layer copies |
| "Debian headless: split installer pool closed the UEFI install" | `release/debian/config/package-lists/aicore-installer-pc.list.binary` + `aicore-installer-efi.list.binary` (commit `3016ea2`); build `release/debian/build.sh`; records in the AIOS release paperwork (`release-20261203/debian/`, workspace) |
| "Browsermode gen 2: firmware payload + live-OS feel + Herdr/registry/GLOSSARY in-image" | `release/debian-browsermode/config/package-lists/aicore-firmware.list.chroot`; desktop list `aicore-desktop.list.chroot`; payload under `release/debian-browsermode/config/includes.chroot/usr/share/aicore/` (commit `b7f2400`) |
| "Gen 3: speakers (UCM), camera, headroom grading, first-boot test, kernel auto-update, Tailscale default, always-seat" | Package lists `aicore-browsermode3.list.chroot`; layer libexec `headroom.py`, `first-boot-test.py`, `kernel-update-state.py` (in `release/arch-full/layer-src/libexec/` and the browsermode layer copies); seat unit `aicore-seat.service` (commit `f4723bb`) |
| "Gen 4: real dashboard UI in-image, audio kernel-flag root cause removed, sizing before indexing, first-screen gate" | Package list `aicore-browsermode4.list.chroot`; browsermode tree at commit `8903ce3` |
| "Herdr harness: ten tabs on the system's own state, seeded at first boot" | `release/debian-browsermode/config/includes.chroot/usr/share/aicore/herdr-harness/` (harness modules + `aicore-herdr` launcher, commit `9c12a39`); Arch payload registry `release/arch-full/payload/base-registry.json` |
| "Arch full package: install image, installer, desktop, layer" | `release/arch-full/` — `build.sh`, `profile/`, `install/aicore-install.py`, `desktop/` (greetd/Hyprland/Quickshell), `layer-src/` (commits `3c85b98`, `387315c`) |
| "Arch track (Dec 3): donor analysis + strip classification, nothing auto-removed" | `release/arch/STEAL-LIST.md`, `release/arch/strip-classification.csv`, guard `release/common/protected-payload.txt` + `strip-classify.py` |
| "Engine room: router, floor, census, seats, guidance corpus" | `source/core/` (`loop.py`, `floor.py`, `census.py`, `models.py`, `pipes.py`, `quick_actions.py`, …); corpus `source/guidance-corpus/` (also carried in both OS trees) |
| "C++ conduit experiment" | `cpp-conduit/` with its own `cpp-conduit/TRANSLATOR.md` |
| "Every failure becomes a delta; self-facts re-derived from live state" | `release/common/aicore-layer/libexec/reality.py` + `aicore-reality.timer`; doctrine in `source/guidance-corpus/05-failure-lessons.md` |
| "The Phase 7 gate is data, edited through the change desk" | House dashboard `gate.json` + `changes.py` (george-lab, not this repo); generated view `GATE.md`; push condition closed 2026-12-10 with this push's commit recorded there |
| "Sandbox line is operational, not in this tree" | House SOP `docker-sandboxes-SOP.md` (george-lab); only trace in-repo: `selfmaint/proposals/gloss-config-sandbox-unread.md` |
| "Numbers are proposals" | Spec §3 thresholds flagged PROPOSED in the segment translators and the release records |


---

## Addendum — 2026-12-12 (DRAFT, prepared for the next push; uncommitted)

_This addendum covers everything landed since the 2026-12-10
Phase 7 push (`e620b0e`): browsermode5, browsermode6 and its
security respin, Arch rev2/rev3 and rev4/rev4.1, the Muse Test
Link, and the rulings that shape them. Claims below tie to the
graded records in the AIOS release paperwork
(`release-20261203/`, workspace), not to intention._

### Plain layer — what changed

**The Debian OS (browsermode5 → 6).** The live/install image now
carries the real 20+-tab dashboard as its desktop landing screen
(first-screen gate: an actual screenshot, checked item by item),
an SSH door that works, a hardware-conformance stage (the install
measures the machine it lands on — census, then drivers, then
model sizing, then loops), and a model that is *downloaded to fit
the machine at install time*: the netpuller is the default, the
small bundled model is only the fallback. Frigate and Home
Assistant ship installed and running on the node itself, fitted
to the cameras and devices the install actually found — no
household's configuration is baked in; the tree is scrubbed of
the reference install's profile and a guard fails the build if
any of it creeps back. Dictation and transcription work offline.
The security pass on this image found one critical flaw — the
shipped Frigate version carried a remotely exploitable bug —
and its repair (newer Frigate bound to loopback, newer Home
Assistant, guided onboarding for what Home Assistant needed) is
built into the tree; the rebuilt image's live grading is still
owed (see Honest state).

**The Arch OS (rev2/rev3 → rev4.1).** The Arch track stopped
trailing Debian: the same dashboard, the same install chain, the
same netpuller, graded side by side. Its security pass caught
the mirror-image flaw — SSH password login was effectively on,
paired with a shipped default password — and both legs are
closed and behaviorally proven: SSH is key-only, and there is
**no default password at all**; the installer refuses to touch
the disk until the owner sets one. Kernel updates land inside a
reboot window the owner picks at install, announced two hours
ahead on the dashboard, by notification, and as a delta.

**Two rulings now shape both bases.** The *live* session is
full-power by design (Zak's "yolo OS" ruling, 2026-12-11): stock
live user, autologin, in-session sudo — utility and anonymity
first; deep protection belongs to the *installed* system only,
and the records grade the live session as designed, not as a
defect. And the **Muse Test Link** (2026-12-11): a testing-only
door in test builds — a greeter toggle, default on in test
builds and absent on production, key-only, reachable only over
the owner's Tailscale network, announcing itself on a
tailnet-only endpoint so Muse can reach a fresh test machine
after the owner approves. It is landed in both trees, unbuilt;
its live grade waits for the next revisions and the owner's
metal test.

### Precise layer — new claims → code / record

| Plain claim | Where it lives / where it is proven |
|---|---|
| "bm5: SSH door, API tab, adjust permissions, conformance order" | Commit `4b3871f`; record `release-20261203/debian/BROWSER-MODE5-BUILD-20261210.md` |
| "Arch rev2/rev3: real dashboard ported, profile scrub, SSH key through install" | Commit `823e183`; record `release-20261203/arch/ARCH-REVISION-20261210.md` |
| "bm6: netpuller default, .cpp conduit runnable, expansion surfaces, Frigate/HA on-node" | Commit `6c8159a` (9 files; the wider bm6 tree state is working-tree — see Honest state); record `release-20261203/debian/BROWSER-MODE6-BUILD-20261210.md` (battery 19/19, persona 30/31) |
| "bm6 security pass: Frigate CVE-2026-25643 critical; repairs specified" | Record `release-20261203/debian/BM6-SECURITY-PASS-20261211.md`; respin tree state in `BROWSER-MODE6-RESPIN-20261211.md` |
| "Arch rev4.1: battery 19/19, untouched-boot gate, no default credential, D-3 reboot window" | Commit `67523c8`; record `release-20261203/arch/ARCH-REV4-BUILD-20261211.md` |
| "Muse Test Link in both trees, unbuilt" | Commits `bfabdc6` (Arch) + Debian working tree (`test-link.py`, `aicore-testlink.service`, `build-flavor.conf`); `release-20261203/arch/ARCH-TEST-LINK-ADDENDUM-20261211.md` |
| "Live = designed (D-1); reboot window + announcer (D-3)" | Zak's rulings 2026-12-11 13:01 ET; graded in the rev4.1 record (D-3) and both security records (D-1) |

### Honest state at this draft

- Five local commits sit ahead of the remote (`4b3871f`,
  `823e183`, `6c8159a`, `67523c8`, `bfabdc6`); nothing here is
  pushed until Zak calls it.
- A large body of Debian-tree work (the bm6 image source as
  built, the respin repairs, the Test Link files) is still
  **uncommitted working tree** — the respin commit deliberately
  waits for the respin ISO so commit, ISO, and record agree.
- The respin's rebuilt image and live security sweep are owed:
  they wait on PC memory headroom (a watcher holds the trigger).
- The Muse Test Link is in-tree on both bases, **unbuilt**; its
  metal flow is the owner's test and is not claimed here.
- Metal-only verdicts still owed to Zak's boots: Debian
  sof-rt5682 audio, GPU driver legs on real GPU hardware, the
  Arch metal boot itself.
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                
## Addendum 2 — 2026-12-12 (Goose swap-in; local commits, unpushed)

### Plain layer — what changed

**The harness leg is now Goose.** When you ask the dashboard
something that isn't a scripted floor answer, the question no
longer goes straight to the small local model. It goes to
Goose (the open-source agent harness, v1.63.0), which drives
that same local model but can also *use the machine*: thirteen
named tools — read the time, disk, uptime, seat health, loop
state, cameras, recent history; and three things that change
state (take a camera snapshot, queue a transcription, add a
planner reminder). Every state-changing tool is **held by
default**: it only runs while a one-shot approval from the
dashboard covers that exact ask, the approval is spent the
moment it is used, and anything held is written down as a
proposal instead of being silently dropped. Goose itself runs
as its own locked-down user with no root, a config rendered at
install, and every other built-in extension switched off; the
deterministic floor still answers the predictable asks first,
with no model involved. The Muse Test Link also got its real
dashboard toggle in this build (test builds only): it flips,
and the state reads back.

**Debian is built and graded; Arch is staged and waiting.**
The Debian image carrying all of this passed its full battery
(26/26) on a fresh rig install, walked 35 dashboard controls
(29 pipe end-to-end, 2 honest stubs, 3 named by-design, 1
failure — a test-tone playback that hangs on the test rig's
suspended USB headset, a pre-existing audio trait), and passed
the first-screen gate on a real screenshot. The Arch revision
(rev4.2) carries the same swap plus the owed Frigate repair —
the vulnerable 0.16.3 is replaced by 0.18.4 bound to loopback,
with Home Assistant bumped to match — and its tree and payload
are complete and hash-verified, but its ISO build is paused:
the synced tree archive was flagged by an automated
execution-risk check on its way into the build guest, and it
stays unbuilt until Zak says go. No Arch metal boot until
rev4.2 exists.

**The agency question, answered honestly.** Zak's reason for
adopting Goose was agency organization — the old harness gave
"no good experience as of yet" there. On the graded Debian
install, one ask now fans out to four reads and comes back as
one organized report, and one ask runs a snapshot plus a
reminder in sequence with both effects verified outside the
answer. Open-ended "summarize what's been happening" asks are
the weak leg: they converge most of the time, not every time,
and the variance is the small local model's, not the pipes' —
every attempt served the right tools, mediated the
permissions, and logged what happened.

### Precise layer — new claims → code / record

| Plain claim | Where it lives / where it is proven |
|---|---|
| "Dashboard → Goose (ACP) → bridge → tiers; floor first" | `libexec/dashboard.py` ask lane; `libexec/aicore-goose-bridge.py` (manifest, mediator, held-write store); record `release-20261203/debian/GOOSE-SWAP-BUILD-20261212.md` |
| "Goose: pinned binaries, locked config, no ambient root" | `install-layer.sh` goose stage (sha256 pins; mismatch = named gap); `systemd/aicore-goose.socket` + `aicore-goose@.service` (socket activation, ProtectSystem=strict); rendered config disables all 13 unlisted platform extensions |
| "Battery 26/26 incl. live goose_link probes" | `libexec/first-boot-test.py` `check_goose_link`; rig record in the build record above |
| "Walk 29 PIPE / 2 STUB / 3 NAMED / 1 FAIL (A3 tone)" | `walk-debian-final-iso.json` (build workspace); per-control detail in the build record |
| "Test Link toggle is real (M3 PIPE)" | `dashboard.py` `/api/testlink` + `test_link` in `/api/setup`; `dashboard-ui/app.js` Setup card (test flavor only) |
| "Arch rev4.2: Goose + Frigate 0.18.4 loopback + HA 2026.12.2, build paused" | `release/arch-full/` tree + `stage/SHA256SUMS` (frigate `c070025a…`, ha `e0eeba73…`); record `release-20261203/arch/ARCH-REV42-GOOSE-F1-20261212.md` |

### Honest state at this addendum

- The Goose commits are local on the PC repo; **nothing is
  pushed** — the next push is Zak's word, as before.
- The Debian Goose ISO (sha256 `fe001c0f…`) is rig-graded,
  not metal-graded; tonight's laptop metal test remains the
  respin build's, per Zak's 13:09 ET ruling.
- The Arch rev4.2 ISO does not exist yet (see above); the
  no-Arch-metal-boot recommendation stands until it does.
- AG3-class open-ended synthesis on the 3B seat is
  intermittent; the record says so with its receipts.

---

## Addendum — 2026-12-14: the final-revision fix-all (metal gates)

### Plain layer

Zak tested the previous build on his real laptop and handed back a
list of everything that was wrong. This revision fixes that list in
the build itself, not just on his machine:

- **One search bar.** Asking a question now checks, in order: the
  instant script floor (arithmetic and the like answer in
  milliseconds), the machine's own ranked index and memory, the
  Goose agent lane, the local model, and finally the web. A model
  refusal is never shown as if it were an answer, and questions
  about current events escalate to a sourced web answer.
- **Honest labels.** The dashboard and Ask now name the model that
  is actually loaded (on Zak's laptop, the net-pulled
  Qwen2.5-3B), because the component that downloads a model now
  rewrites the seat record every time it runs.
- **The Setup tab tells the truth about time.** The first-boot
  record is labeled with its age, and a live re-probe of the
  machine's state sits beside it.
- **Install safety.** The installer reads the whole install source
  and checks it BEFORE anything partitions the disk; the build
  itself now fully decompresses its own image as a gate.
- **Small breakages fixed at the root:** sound-card config files
  are world-readable (the laptop's silent audio), the image ships
  a real /etc/hosts, a real hostname, and SSH host keys, the
  desktop key bindings match what was fixed by hand on the metal,
  and Home Assistant's full requirement closure — including the
  native turbojpeg library — actually survives into the installed
  system.
- **Grades:** Debian battery 30/31 on the first final-revision
  build; its one failure (the turbojpeg library being swept away
  after install) was root-caused and fixed, and the Arch battery —
  run on the fixed tree — passes that same check. Arch battery
  25/28: two of its three failures are defects in the checks
  themselves (named in the record), and one is real — on Arch, the
  Goose binaries do not yet survive the install step onto the
  installed system, so an installed Arch node currently has the
  bridge but no Goose engine behind it. No Arch metal boot has
  happened; both ISOs are rig-graded, and Zak's laptop (with these
  fixes applied in place) is the metal test.

### Precise layer — new claims → code / record

| Plain claim | Where it lives / where it is proven |
|---|---|
| "One bar: floor → ranked index + memory → Goose → seat → frontier → web; refusal never ships" | `libexec/dashboard.py` /api/ask (both trees); commits 77ee495 (Debian), 6cebdda (Arch port), 8553eb7 (memory-leg guard); rig ask receipts in both battery records |
| "Seat labels render the LOADED model; netpuller rewrites seat-choice.json on every outcome" | `loaded_model()` in dashboard.py; netpuller seated-block rewrite; battery `seat_state_refresh` PASS both bases |
| "Setup tab: record age labeled + live re-probe beside it (gate 19)" | `/api/setup` `live_now`; rig receipts both records |
| "Verify source BEFORE partitioning; build-side full decompress" | `includes.installer` preseed partman/early_command → `aicore-verify-source.sh`; `debian/verify-install-source.sh` in build.sh; receipt VERIFY_SOURCE_OK (153,692 files, full decompress) |
| "UCM 0644 / hosts+hostname+host keys / desktop binds in-tree" | commit 2e5c8c9; battery `ucm_modes_sink` + `image_completeness` PASS both bases |
| "HA closure incl. native libturbojpeg survives" | 0300 hook pins + commit 7fbd5f7 (apt-mark manual vs purge); battery `ha_requirement_closure` PASS on Arch rev4.2 fixed tree |
| "Battery counts: Debian 31 checks, Arch 28 checks (5 new gates checks)" | commit af7d9f0 (gates fold); records FINALREV-BUILD-20261214.md (30/31) and ARCH-REV42-BATTERY-20261214.md (25/28) |
| "Arch goose_link real defect: binaries absent on installed system" | ARCH-REV42-BATTERY-20261214.md §goose_link — install layer drops /usr/lib/aicore/goose; live image verified good |

### Honest state at this addendum

- This push (Zak's 2026-12-14 order) carries the whole line:
  gates fold, build-tree fixes, code gates both bases, HA hook fix.
- Debian's ha_requirement_closure was graded FAIL on the ISO built
  before commit 7fbd5f7 and PASS on the Arch ISO built after it;
  a Debian ISO rebuilt from the pushed tree has not been
  re-batteried yet.
- Arch installed-system Goose, the Arch frigate_loopback check
  parse defect, and the test-link check crash on a logged-out
  Tailscale are open, named in the Arch record.
- The installer's own preseed verify leg grades only at a
  real-installer test; the rig's install path does not exercise it.

## Addendum — 2026-12-16: the flake OS line lands in the repo (§19 probation)

### Plain layer — what this push is

- **The modular flake OS is in the repo for the first time.**
  Since 2026-12-14 it lived as a working tree on the build PC;
  this push imports the whole tree under `flakes/` — registry,
  atoms, compositions, hosts, tools, grading records — plus its
  design record and the sdb install plan.
- **The registry is the config.** Sixty named blocks in nine
  categories generate the base. You change the system by
  changing the list, never by editing a running machine. Take a
  block out of a composition and the base is what it was before
  the block existed.
- **One standard set of blocks, adjusted per machine — never
  forked.** The PC runs the full spread; the laptop direction is
  the same set trimmed to a console role; a node differs from
  another only by adjustments the record names.
- **The new composition, pc-sdb, is the probation install.** The
  flake OS goes onto the PC's extra SSD and dual-boots beside
  the Omarchy install already there, which stays untouched and
  stays the default boot. The flake OS earns the whole machine
  by being tested, on the owner's verdict — and the success
  condition is the owner's own: if the OS is right, it replaces
  everything except backups and delta records.
- **The router is real, graded, and not yet in the shipped
  system.** The always-seated arbiter block passed its lab
  grades 8/8. It is being wired into the pc-sdb install as this
  push is written; the wiring and its first live grade are a
  follow-up commit, not part of this one.
- **The README now tells the current truth.** The flake OS
  leads as the current line; the baked-base release line
  (Arch/Debian/CLI) is documented as the earlier, completed
  line it is; the status section names what has receipts and
  what does not — including that no bare-metal boot of the
  flake OS has happened yet.

### Precise layer — new claims → code / record

| Plain claim | Where it lives / where it is proven |
|---|---|
| "Registry is the config; 60 blocks, 9 categories" | `flakes/registry.nix` (the list); `flakes/FLAKE-REGISTRY.md` (the rendered table of contents); `flakes/tools/gen_atoms.py` + `render_registry.py` (generation) |
| "Same set, named adjustments only (node classes)" | Design record §18/§18b in `flakes/MODULAR-BASE-PROPOSAL-20261214.md`; compositions evaluate from the one registry |
| "pc-sdb = pc with only the disk layout replaced" | `flakes/hosts/pc-sdb.nix` — imports `hosts/pc.nix`, replaces `fileSystems` wholesale via `lib.mkForce` (sdb1 ESP `AICOREBOOT` → /boot, sdb2 btrfs label `nixos` subvol `@` → /, sdb3 ext4 `CommunityData` → /mnt/community-storage, sda1 /mnt/storage unchanged) |
| "§19 probation: Omarchy intact + default; OS earns the machine" | Design record §19 (ruling, 2026-12-16 12:10–12:13 ET) + §19b (same-day execution authorization, 12:36 ET) in `flakes/MODULAR-BASE-PROPOSAL-20261214.md`; plan `flakes/INSTALL-SDB-DUALBOOT-PLAN.md` (GPT layout, verified hold-copy of kept files, one Limine chainload entry, rollback) |
| "Both compositions evaluate; shipped line unbroken" | `flakes/flake.nix` — `nixosConfigurations.{pc,vm,pc-sdb}`, `packages.iso-sdb`, `checks.pc-sdb-evaluates`; eval receipts in the install-prep report (pc and pc-sdb drvPaths both resolve) |
| "Router built + graded 8/8, deliberately unregistered" | `flakes/atoms/router/` + `flakes/atoms/task-router/` (incl. `atoms/router/UNREGISTERED.md`); registry-check reports exactly the two held items (router, task-router) and nothing else |
| "Install paths: NVMe endgame + sdb probation" | `flakes/INSTALL.md` (verify-source step 0, NVMe labels per `hosts/pc.nix`, secrets by the owner's hands) and `flakes/INSTALL-SDB-DUALBOOT-PLAN.md` steps 0–10 |
| "Secrets in the tree are ciphertext only" | `flakes/secrets/pc.yaml` — sops/age `ENC[...]` values; no plaintext credential is committed |
| "Grading receipts ride with the tree" | `flakes/grading/` (atom grades, build logs incl. the 2026-12-15 ISO build log) |

### Honest state at this addendum

- This push rides a new branch, `flake-os-20261216`, based on
  the last pushed commit (5ee50ee). The three local-only shadow
  commits on `cpp-base-20261122` (the truth-bomb staging,
  ddf1667 / 5b63db3 / deed938) are **not** in this push — their
  no-push hold stands until the owner names them.
- The router integration (registry render + router wired into
  the pc-sdb composition) is the install run's work, landing
  with the install itself; it will arrive as a follow-up commit
  on this branch. This push's registry still shows the router
  held, because at this commit point it is.
- The sdb install was mid-flight when this push was prepared
  (verified hold-copy running). Any tree change the install run
  makes after this commit point rides the same follow-up commit.
- Excluded from the import, by name: the build-output symlinks
  (`result`, `result-iso`, `result-pc`, `result-vm`) and two
  editor backups (`flake.nix.pre-sdbvariant`,
  `hosts/vm.nix.pre-stagingkey`). A `flakes/.gitignore` now
  keeps them out. In the main checkout, four pre-existing
  untracked backup files remain uncommitted, untouched.
- No bare-metal claim is made anywhere in this push: first
  boot is the owner's, and the metal verdict is his.

## Addendum — 2026-12-16 (follow-up): the router integration lands (§19b/§20b)

### Plain layer — what changed

- **The router is in the system now.** The registry was
  rendered with the router and its task companion included —
  62 blocks where there were 60 — and the registry check
  passes with them in. The pc-sdb composition switches the
  router on, with its CPU plan, and the dual-boot install on
  the extra SSD was carried out on 2026-12-16 with the router
  inside it.
- **The router also exists as a drop-in container.** The same
  router is packaged as an OCI image; the image was built and
  smoke-tested (it starts and answers), and the image file is
  staged with the deliverables on the build machine and
  inside the installed system. The image itself is not in
  this repo — its build definition is.
- **A safety fix rode along.** A tier whose spec names no
  systemd unit is an external tier — the protected camera
  recorder is the standing example. The router now states
  plainly that such tiers are observed, never actuated, and
  skips them in every control path. The router's acceptance
  grade was re-run after the fix: 8/8.
- **What has NOT happened:** no bare-metal boot of the flake
  OS yet. The router's first live systemd plug-actuation
  grade — the one grade this integration still owes — lands
  at the owner's first boot. Nothing in this commit upgrades
  that claim.

### Precise layer — new claims → code / record

| Plain claim | Where it lives / where it is proven |
|---|---|
| "Registry rendered at 62 blocks; check passes with the router in" | `flakes/registry.nix` (entries `router`, `task-router`); `flakes/FLAKE-REGISTRY.md` (the rendered table); pre-render backups (`registry.nix.pre-router`, `FLAKE-REGISTRY.md.pre-router`) stay on the build machine, excluded by `flakes/.gitignore` |
| "Router enabled in the pc-sdb composition" | `flakes/hosts/pc-sdb.nix` — `aicore.blocks.router.enable = true;` + `aicore.blocks.router.cpuPlan.enable = true;` |
| "Drop-in container: same router, OCI-packaged" | `flakes/flake.nix` — the `router-image` package (`pkgs.dockerTools.buildLayeredImage`, name `aicore-router`, tag `20261216`; the bundle is `atoms/router/routerd.py` + `tiers.json` + the rendered `FLAKE-REGISTRY.md` as its corpus). The built image tar lives with the deliverables, not in git |
| "External tiers are observed, never actuated" | `flakes/atoms/router/routerd.py` — `tier_external` events plus unit guards in the start/stop/status control paths (a spec with no `unit`, or no `cmd`, is skipped by design) |
| "Acceptance re-graded 8/8 after the fix" | `flakes/grading/router-grade/grade-summary.json` (`all_pass: true`, 8 properties) + `flakes/grading/router-grade/events.jsonl` |
| "The 2026-12-15 hold record is provenance, not current state" | `flakes/atoms/router/UNREGISTERED.md` — status header added 2026-12-16 on top of the original hold text |

### Honest state at this addendum

- This is the follow-up commit the 2026-12-16 flake import
  named: at that commit point the integration had not landed,
  so that push's registry honestly showed the router held.
  This commit carries the landed state.
- The sdb install is complete as an install (system on disk,
  boot entry added, Omarchy default verified by readback) —
  and unproven as a boot. First boot is the owner's; the live
  systemd plug-actuation grade and the metal verdict land
  there or not at all.
- The design record in the tree still ends at §19b; the
  same-day §§20–22 filings (wrap-up posture, the router
  correction, the mode set, the purpose statement) live on
  the build line's record and are not in this commit.
