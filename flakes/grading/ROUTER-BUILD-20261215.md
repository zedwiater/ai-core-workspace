# ROUTER BUILD — Receipts (2026-12-15, ~01:51–02:35 ET)

Zak's order (main chat, 2026-12-15 01:51 ET): *"You have all night build it
you have to restructure the models and there cpu structure and swap style
so they never interrupt one another and properly queue for different modes."*
The component is defined by the structure record
(`MODULAR-BASE-PROPOSAL-20261214.md` §14/§14b/§15/§15b/§15c).

**STAGING DETERMINATION (for the 06:00→07–08 report): the router is NOT in
the staging Zak tests.** It lands behind it as its own graded piece: two new
atoms + a composition variant, built and graded in the build machinery
without touching the standard compositions, the staging VM, or any atom the
staging walk grades. Integration is a named later step (below).

## What landed (all NEW files; no existing file modified)

- `atoms/router/` — `routerd.py` (the router: arbiter + executor lane,
  stdlib-only, deterministic core), `tiers.json` (the tier table — rotation
  knowledge in the deterministic layer, per §15 point 4 "in .cpp for sure"),
  `module.nix`, `flake.nix`, `manifest.json`, `tests/` (mock tier + the
  acceptance suite), `UNREGISTERED.md`.
- `atoms/task-router/` — the operator task flake (status / ask / mode /
  pause / pull / restore / cycle / rollback against the router's face).
- `compositions/router-lab/` — the router switched ON: standard composition
  modules + vm host + router (enable + cpuPlan) — an experiment composition.
- `tools/grade-router.sh` — the acceptance suite as a named tree tool.
- This record + `grading/router-grade/` (event log + summary of the
  container run), `grading/router-flakecheck.log`,
  `grading/router-lab-build.log`, `grading/task-router-grade.log`.

## The structure, as built

- **Tier classes** (tiers.json, from the captured stack): `resident`
  (mic-watch, roam, george-chat, embed — CPU/RAM, NEVER swapped or
  plug-pulled; sensory reporting presence-gated per §14b), `big`
  (george-14 — invoked LAST, single heavy slot), `rotating` (the
  llama-router pool reason-30b/7b + reporter-1b in one slot, gemma/qwen3b
  organs in another, an stt-dictation slot that honestly carries the
  standing STT gap), `service` (dashboard, hermes), `protected` (Frigate —
  in every layout; the router refuses to pause/pull/cycle it, in code).
- **Non-interruption discipline**: one arbiter thread works per-class
  queues (user > mode > tier > maint, FIFO within class); a running job is
  never signaled; rotation happens only at job boundaries, one swap at a
  time; every anticipated delay emits a `heads_up` event BEFORE the wait.
- **Plugs (§15b depth)**: pause (freeze) / pull / restore / rollback /
  fresh flake cycle. Maintenance is predictive-first: degradation past a
  per-tier threshold → `predictive_warning` → fresh cycle scheduled at the
  next job boundary. A component found dead is fresh-cycled automatically.
  Rollback uses a tier's declared `prev_cmd` when the table carries one,
  else degrades honestly to a fresh cycle and says so in its receipt.
- **Executor lane (§15c)**: search-bar default = index search over the
  registry corpus; first-word `George`/`system`/`web` are hard routes;
  unprefixed input is routed by action recognition; presentation is
  smart-apps first, relevance next; legs run in parallel threads while the
  big model responds. Web providers in order: DuckDuckGo, Wikipedia
  OpenSearch fallback — the answering provider is named in receipts.
- **CPU structure (declarative)**: `module.nix` cpuPlan pins router to
  core 0, residents to 0-3, the rotating pool to 4-11, the big seat to
  12-31 (32-thread PC shape; the plan is data, re-cut per machine).

## Grades — all PASS, with receipts

1. **Atom flake checks** (`grading/router-flakecheck.log`): `nix flake
   check` RC=0 for both atoms (manifest shape, core compiles + tier-table
   invariants, module composes).
2. **Acceptance suite** (`tools/grade-router.sh`, run in aicore-build;
   full event trail in `grading/router-grade/events.jsonl`, summary in
   `grade-summary.json`): **8/8 PASS** — and the same 8/8 on an earlier
   VM-side run, so the result is not environment-specific.
   - *presence-gate (§14b)*: report held with presence unconfirmed; flowed
     once roam's network check confirmed presence.
   - *(a) non-interruption*: a 4s job on task-alpha ran unsignaled to its
     boundary while a sensory burst, an index ask, and a rotation demand
     contended; rotate_out ts ≥ job_end ts; the queued beta job then ran;
     resident + protected pids stable, zero signals received.
   - *(b) mode queuing*: two concurrent mode swaps applied in order with
     no interleave; every rotate_in preceded by its heads_up.
   - *(c) plugs*: pause froze the service tier's heartbeat (114→114 over
     the pause window), restore resumed it (→118); resident pause and
     protected pull both REFUSED with receipts; idle rotating tier pulled.
   - *(d1) fresh cycle on failure*: SIGKILLed tier detected, cycled to a
     new pid, healthy, 0.91s downtime; no other tier disturbed; no reboot.
   - *(d2) predictive*: degradation injected (pid-pinned) → warning BEFORE
     any failure; the running job finished to its boundary; the predictive
     cycle landed after the boundary, healthy, new pid.
   - *(e) parallel lane + grammar*: web leg completed at ts inside the big
     job's 5s window (overlap receipted); `George …` was the ONLY ask that
     escalated to the big tier (escalations 0→1 across the whole suite);
     `system …` returned index-only options; action asks led with
     smart_app options. Provider honesty: DuckDuckGo served its
     anomaly/challenge page to the container — the router logged
     `web_provider_failed (ddg anomaly/challenge page)` and the leg was
     answered by the Wikipedia fallback, named in the receipts.
   - *residents-untouched*: across the entire suite, the resident and
     protected mocks kept their pids and received zero signals.
3. **Composition** (`grading/router-lab-build.log`): router-lab toplevel
   BUILD_RC=0. Unit receipts from the built system: `aicore-router.service`
   present, ExecStart = routerd + production tiers.json, systemd backend,
   port 8077, `CPUAffinity=0`; `george-14-cpp` CPUAffinity `12-31`;
   `llama-router` `4-11`; `mic-watch` `0-3` — the CPU plan is in the
   generated units, not just in the source.
4. **task-router activation** (`grading/task-router-grade.log`): built by
   name from its atom; `status` returned the live router status;
   `ask "system flake registry"` returned the index route with the
   registry hit.

## Bugs found by the grading and fixed (fix-on-find, receipted)

1. **"Stopped" wasn't stopped**: the proc backend's stop returned when the
   process-group leader (a shell) exited on SIGTERM, while the server
   child was still in its graceful-exit window holding the port — the
   replacement tier then raced the corpse (one mid-grade /infer died with
   "remote end closed connection"). Fix: stop now waits until the whole
   process group is extinct. The suite caught it; the fix is graded by the
   same suite.
2. **Harness contamination**: mock tiers are setsid orphans — a crashed
   suite run left mocks bound to the grade ports, and the next run's
   receipts were lies (the router was blamed first). Fix: unique port
   block per run, orphan reaping, and a boot sanity assertion (each tier's
   server pid must live in the process group the router started).
3. **Predictive leg completed**: the first health-loop draft only warned
   on degradation; the shipped loop also fresh-cycles a component found
   dead (once per failure, at a job boundary) — §15b's failure rule.

## Named limits — not graded, not smoothed

- **systemd backend actuation** is graded at the generated-unit level
  (composition build + unit inspection). Its plug actions were NOT
  exercised against a live systemd user session tonight: the rig guest
  belonged to the 06:00 staging (senior deliverable), and the live PC's
  seats were not restructured (production is live; Frigate protected).
  The discipline code path is identical across backends; only the
  actuator differs — the live-session exercise is the first grade owed
  when the router integrates.
- **Rollback** with a declared `prev_cmd` was not exercised end-to-end
  (no production tier declares one yet); the fresh-cycle-equivalent path
  is the one in the receipts.
- **Index leg** is token-ranked retrieval over the registry corpus; the
  embedding leg (nomic-embed) is the named upgrade path, not faked.
- **Registry state**: `tools/check_registry.py` currently FAILS with
  exactly two lines — "atom router on disk but not in registry", "atom
  task-router on disk but not in registry" (verified). Deliberate: see
  `atoms/router/UNREGISTERED.md`. **Integration step** (post-staging, on
  Zak's word): run `tools/render_registry.py`, re-run registry-check,
  then enable the router in a chosen composition (router-lab is the
  graded candidate shape).
- **router-lab relative inputs**: the committed composition spells its
  inputs relatively; consumed as a copied leaf flake (the container's
  /src), nix's store copy makes `../..` climb out of the copy and pure
  evaluation refuses it (error receipted in the first build log). The
  graded build used an equivalent wrapper with absolute path inputs —
  identical module list and options, only input URL spelling differs.
