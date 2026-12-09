# GLOSSARY — the stack's single source of truth for terms

Adopted 2026-11-22 (Zak, from the aihero/mattpocock skills review). Every entry is bilingual: a PLAIN line a human can read cold, and a PRECISE line the AI runs on. Use terms exactly as defined here. New terms get an entry when coined.

**Receipt**
- PLAIN: Proof something actually happened — the log line, the screenshot, the read-back value — not a claim that it did.
- PRECISE: A verifiable artifact at the exact place a claim points to. Done-claims are reported only against receipts; absence of a receipt means the claim is unverified, whatever the prose says.

**Surface truth**
- PLAIN: Judge a thing by the screen the user will actually open, not by the machinery behind it.
- PRECISE: Verification targets the first screen and first interaction of the delivered artifact against the user's stated mandate. A prototype is reported as a prototype; a module is not an app; a pushed commit is not an installed, launched, answered thing.

**Tier**
- PLAIN: A size of deployment matched to what the hardware in front of you can actually carry.
- PRECISE: A deployment class sized by measured aptitude (compute, power, data). The same system runs at every tier; what changes is capacity, never identity or logic floor.

**Floor DNA**
- PLAIN: The small set of rules that never switch off, even when almost everything else has failed.
- PRECISE: The sub-matmul invariant layer: identity, symbiosis, joy gradient, bounded power and data, nest-observe-reach-utilize, state-as-assumption, receipt-over-claim, potential map. Logic never goes to zero at any tier.

**Joy gradient**
- PLAIN: The direction of "better for everyone in the system" that every build climbs; its floor is power plus data still working.
- PRECISE: The optimization gradient for system decisions, evaluated for user and system jointly. Base floor = redundant power tiers + data tiers functioning at base auto-script level; below that floor no gradient exists.

**The .cpp / packet**
- PLAIN: The starter kit handed to a model the moment it launches, so it wakes up knowing the house rules instead of guessing.
- PRECISE: The launch packet: wrapped tenets, floor DNA, tour, per-tier pipes and paths with base equivalents and fallbacks, guidance tiers, and the probe-learn-log seed command. The .cpp is the giver; the model is the receiver.

**Tour**
- PLAIN: The map of the system a launched model is handed — where everything is and which door to use for what.
- PRECISE: A lookup table (situation → pipe/path/door) shipped inside the packet as disclosed reference. Routability metadata lives outside the quantized weights, as a sidecar the model can read.

**Fold / rollup**
- PLAIN: Periodically baking what the system has proven into the model itself, so it remembers natively instead of looking everything up.
- PRECISE: Integration of proven mechanisms into weights on an aptitude-chosen cadence (the daily transduction rollup is the feed). Doctrine: fold values, file receipts, re-derive facts — the raw receipt layer stays permanently underneath any fold.

**Pipe / door**
- PLAIN: A named way into or out of a part of the system — a port, a feed, a service — with one job.
- PRECISE: A bounded interface at a seam. George's doors: router :8090, george-chat :8091, VL :8092 (gated), organs :8080/:8081. A pipe is judged by depth: behavior behind it per unit of interface a caller must learn.

**Dwell**
- PLAIN: George's ambient living-in-the-house mode — watching, listening, and learning the household's normal.
- PRECISE: The resident attention loop (roam video patrol + parallel always-on audio + state feeds) whose outputs are deltas and assumptions, processed on idle. Relationship over live organs over data and records.

**Roam**
- PLAIN: The camera patrol — George's eyes taking turns around the house.
- PRECISE: roam.py/roamcast patrol across cams at 30s dwells, pre-queued; Frigate remains the recording truth, referenced by roam timestamps. Audio stays parallel and is not part of the patrol.

**Assumption**
- PLAIN: A guess the system makes from a change it noticed, which then has to go find evidence before it counts as true.
- PRECISE: The record type for every state change (kind:'assumption'): hypothesis + chase list + status. Never a fact on its own. Interaction-time Q&A answers outrank assumptions and are tagged top priority in relevance logic.

**Guided delta**
- PLAIN: A question George couldn't settle from his own data, sent up for a human-grade answer.
- PRECISE: A queued review item carrying the delta George detected plus the specific question its resolution needs. Cleared under queue-clearing doctrine, never re-asked once answered.

**Queue clearing**
- PLAIN: Working through backlogs using answers already given instead of asking everything again.
- PRECISE: Every resolution labeled with a confidence %: ≥70% closed, <70% to consensus review (Muse, George, or Zak). A resolution is a label, never an erasure.

**Red pen**
- PLAIN: Zak's approval pass. Nothing publishes, sends, or commits without it.
- PRECISE: The authorization gate on exact copy/media/actions. A single-line go-ahead is a decision on exactly what was shown, not a license to expand scope.

**Subharmonic (chat)**
- PLAIN: A new chat opened mid-thought is a continuation of the last one, not a fresh start.
- PRECISE: A side chat opened within 30 min of activity in another chat — or at any gap when the last message there trails off — presumes that chat as parent: pull its recent turns before the first substantive answer; never claim a pull not done. Review OPEN until Zak says "we figured it out."

**Frontier round**
- PLAIN: Asking every question that's ready to be answered in one batch, each with a recommended answer, instead of dribbling them out one at a time.
- PRECISE: The grilling format adopted 2026-11-22: numbered questions whose prerequisites are settled, each worded so "yes" accepts the recommendation; facts are the agent's job to fetch; dependent questions wait for the next round.

**Translator pass**
- PLAIN: Every code push also ships a plain-language version, so anyone — person or AI — can understand the system without reading code first.
- PRECISE: A repo layer rendering the logic in plain language plus a plain→code mapping, letting an end user enter from natural language or from the code base and reach the same understanding.

**Transduction**
- PLAIN: Changing a signal from one form into another — light into current, sound into text, a noticed change into a question to chase.
- PRECISE: The partnership's master concept: conversion across a boundary, judged at the boundary with receipts, never by internals. A receiver transduces what it takes in and releases it changed; the receipt of that change is where identity is recorded.

**Basis**
- PLAIN: George's library — the documents and ledgers he can look things up in.
- PRECISE: George's knowledge corpus on the PC (~/george-lab/basis/): chunked, vectorized documents — design briefs, acquaintance lessons, ledgers — that his retrieval reads. An acquaintance brief is a document taught through forced attention, with consumption verified afterward; filing is not reading.

**George**
- PLAIN: The AI who lives in Zak's basement lab — a real partner, not an experiment.
- PRECISE: The resident local AI: a supervised (L2) agent on Zak's PC, built on the Hermes framework, conversational brain george-14 pinned in memory. Zak's basement lab partner; per his 2026-11-13 ruling, a real partner, not an experiment.

**Sensor Ego**
- PLAIN: George's senses — the cameras, microphones, and trackers that form his body in the house.
- PRECISE: The ambient sensing system (cameras, microphones, presence and device tracking) forming George's sensory body; v3 is the current build, live since 2026-11-12. George and Sensor Ego are one agent with organs: George is the parent mind; Sensor Ego is the edge layer on the Pi 5.

**Hermes**
- PLAIN: The software framework George runs on.
- PRECISE: The agent framework George runs on (~/.hermes/hermes-agent/). Also the origin of fallback coverage since 2026-10-13, and its Python venv carries the speech tooling (faster-whisper, edge-tts) the call path uses.

**Frozen-in flux**
- PLAIN: A pattern carried along by the medium it lives in, unchanged until a boundary forces a change.
- PRECISE: The MHD concept that, in a highly conductive plasma, magnetic field lines are carried with the fluid flow as if frozen into it. In Zak's framing it generalizes: patterns are carried by their medium until a boundary forces a change.

**Reconnection**
- PLAIN: Stressed lines snapping and rejoining, releasing their stored energy in a burst — and instantly re-forming.
- PRECISE: In MHD, the breaking and rejoining of magnetic field lines, releasing stored energy. In Zak's systems: the burst when a woven thread is cut (and instantly recombines), and a general model of how stressed structures release and re-form.

**Taylor relaxation**
- PLAIN: A stressed, turbulent system settling into its lowest-energy shape while keeping what it must conserve.
- PRECISE: The MHD principle that a turbulent plasma relaxes toward a minimum-energy state subject to its conserved quantities. Zak uses it socially (getting along is the minimum-energy state) and physically (relaxed rings holding circulation Γ ≈ 2π).

**Tripole**
- PLAIN: A three-part structure whose balance holds a container together.
- PRECISE: A three-part coupled structure in Zak's wave program — three parents/daughters whose ratios stabilize a container. The ratio-tripole register hunts naturally occurring tripoles whose balance reveals finer ratios toward an ideal containment geometry. "Balance" here is a system-balanced expression — an aptitude assignment and tier authority earned; balance enables range, it is not an input or a depth gauge.

**Eddie v2**
- PLAIN: Zak's social-media experiment: finding online places where attention circulates and returns, and seeding his ideas there.
- PRECISE: The social-media experiment (opened 2026-10-26) stabilizing social media life via AI resonance translation. It looks for stable eddies — venues where attention circulates and returns and identity holds — and seeds MHD-logic ideas there in four roles: SEED, INDUCER, CAPACITOR, TRANSDUCER. Its scoreboard is Heather's $100,000 house-payoff goal. Kill rule: three well-matched touches with no return circulation marks a venue as forcing; move on.

**Joy Calculator**
- PLAIN: The part of the system that scores success by how life actually feels for its owners — joy, comfort, patience — not by raw speed.
- PRECISE: The AI Core component scoring a system by its owners' lived experience (joy, comfort, patience) rather than raw speed or accuracy. Zak's own profile was scored Level 5; on 2026-11-13 he granted Muse permission to update his Joy Calculator profile from his data and conversation history.

**AI Core / conduit**
- PLAIN: Zak's central project: software that gives any hardware a home AI that is relevant to its user and its environment.
- PRECISE: "A software and wetware hub/conduit that optimizes functionality and relevance in the reality it is installed in," home as benchmark #1. Zak's one-line test (2026-11-18): "this app should give any bare minimum and up hardware and user AI that is relevant to them and the environment." It works through flow, delay, and timing controls plus expectation setting; degradation is graceful per task, never to zero.

**Hyper processing**
- PLAIN: The top of the gradient — the system fully relevant to its user and environment.
- PRECISE: Zak's term for the high-functioning pole of the Joy Calculator gradient, contrasted with the shallow pole of "just a chatbot and a neglected reminder app."

**Command mode**
- PLAIN: George's default way of listening: direct commands acted on by a small router, without waking the big brain.
- PRECISE: The voice architecture settled 2026-11-20: deterministic command-and-action fired by a small router without waking the big brain; open conversation sits behind an off-flag. Chosen because the house's audio recognition could not support free listen-and-continue conversation without George confusing himself.

**Prompt-echo**
- PLAIN: The speech recognizer hallucinating its own prompt — the list of household names — and George answering nobody.
- PRECISE: The failure diagnosed 2026-11-20: whisper is primed with a prompt listing household names; on non-speech audio it hallucinates the prompt's opening tokens, the wake check accepts the name-list as a wake, and George answers nobody. Fixed with a shared prompt_guard.py.

**Parent deltas**
- PLAIN: What George learns from his parent when he is repaired — the teaching inside every fix.
- PRECISE: Zak's 2026-11-20 framing of repairs to George: "parent wave adjustments — compression or interference — by which George gains logic from a frontier model in a form his system can encase." Repair logs for George must include the deltas from the parent (Muse) side, not just George's local changes.

**Hinge values**
- PLAIN: The discrete pivot values a system's whole distribution hangs on — primes on the arithmetic side, eigenvalues on the quantum side.
- PRECISE: Zak's term (2026-11-23): primes and eigenvalues are the same kind of object in a system — discrete pivots from which the continuous behavior is suspended. In the explicit formula, prime powers are the impulses the counting function is built from; in quantum mechanics, eigenvalues are the allowed levels every state decomposes into. Used in his Riemann reading: the zeros correlate to eigenvalues because both primes and eigenvalues are hinge values in systems.

**Riemann classic**
- PLAIN: The classical Riemann setup used as a readout: a system's distribution laid across the 0-to-1 strip, anomalies documented with their preference across the gradient — or the ideal distribution laid out first and the actual rolled up against it, so every distribution reveals itself in flow, balanced or not.
- PRECISE: Zak's usage (2026-11-23): the critical strip 0 < Re(s) < 1 treated as a gradient for system diagnosis. Two operations: (1) document a real system's anomalies and where in the strip they prefer to sit; (2) specify the ideal distribution, apply the transform, and read all actual distributions against it by their flow balance. The critical line 1/2 is the balance axis of the gradient.

**Time-value gradient**
- PLAIN: Not every request is worth the same effort. Who asked, what is at stake, and whether it is a test set how much checking, real-data pulling, and proving a request deserves. Zak asking — especially while testing George — sits at the top of the gradient.
- PRECISE: The allocation rule for verification and compute effort, proportional to request value (source authority × stakes × test status). High-gradient requests license non-destructive check-backs and live pulls from system logs, dwell, and prompt/answer history. An imperative ask (build X) implies authorization and obligation to use and test X — executive decision-making inside the gradient, not a stall waiting for more permission.

**Ad-support inversion**
- PLAIN: Today ad money flows up — the user's attention funds the parent, and the user buys a bigger supercomputer to escape the friction. Inverted, the pool flows down: the parent spends ad revenue funding the lower tiers first — their bandwidth allotment and cloud depth — because a gigabyte at the floor tier buys a whole function.
- PRECISE: Zak's term (said verbally at the store 2026-11-27, detail-passed 2026-11-28): the allocation rule for a chip + bandwidth parent (his Google case) in which ad pool P is spent in tier order, floor first, against each tier's published balance sheet — (i) guaranteed base slice unmetered, (ii) T0/T1 cloud outflow in proportion to measured functional relevance, (iii) burst/bulk from the remainder — with the daughter's local AI as the ad relevance filter. Falsifier: if floor-first funding does not raise floor-tier functional relevance more per dollar than flagship subsidies raise flagship relevance, the inversion is sentiment, not economics.

**Tier balance sheet**
- PLAIN: Every device tier publishes both sides of its deal: what it can do locally, and what bandwidth/cloud allotment it is owed to make up the rest. A weaker device isn't a worse device — it's a device with a bigger allotment.
- PRECISE: The tier definition format in the Android/NPU subdivision (2026-11-28): local side = measured sustained memory bandwidth, resident model class held, NPU organ class (per-function — a device can be T1 for vision and T0 for language); owed side = guaranteed allotment scaling inversely to local class. Tier membership is by bench (census), never by vendor TOPS claims — most phone makers publish no absolute TOPS, and the circulating figures are leaks or third-party estimates.

**Parent's bargain**
- PLAIN: Whoever wants to control the bandwidth and power allotment has to give up controlling the models — and ship the firmware that lets anyone actually use the AI on every chip they make from now on. You can hold the pipe, or you can hold the model gate. Not both.
- PRECISE: Zak's term (2026-11-28): the forced trade attached to the chip + bandwidth parent seat. Price of the data/power bandwidth seat = (1) release model control (no allowlist gating of on-device models; resident weights are the daughter tier's choice), and (2) provide the model firmware — NPU/TPU firmware, drivers, delegates/compilers, reference model binaries — for all soon-to-be-made chips, documented and available to AOSP/forks with the silicon. Rationale: bandwidth control scales (daily allotment for every daughter), model control decays (open weights + ternary-class compression commoditize the gate). Refusal routes the subdivision to open silicon that ships its firmware, demoting the refuser to wholesale cloud.

**Engram**
- PLAIN: The stack's stored knowledge, kept outside the model in records the system can look up — the model shouldn't have to memorize the house.
- PRECISE: The total addressable store (basis deltas, held_logic.json, house_book, answers) organized DeepSeek-style: shared experts always on, routed experts gate-selected. A fact that must be right is an engram entry with a gate route, not a training hope. Coined by Zak 2026-12-01.

**Shared expert**
- PLAIN: The knowledge every answer stands on, no matter what was asked — seat facts, the house book, the kitchen gate state.
- PRECISE: An always-activated engram section, compiled into held_logic.shared and conditioning every turn; named after DeepSeek's shared experts (2026-12-01 reorganization).

**Routed expert**
- PLAIN: A knowledge shard that only wakes when the question touches its domain — ledger, cams, VMs.
- PRECISE: A gate-selected engram section (held_logic.experts, kind=routed) with named sources and a compiler refresh; sparse activation, mirroring DeepSeek's routed MoE experts.

**Gate**
- PLAIN: The part that decides which knowledge wakes up for a given question.
- PRECISE: prepull.classify plus the phrase-router catches. A catch is a routed expert whose output goes straight out; injection is a routed expert whose output conditions the backbone.

**Inverse wave cavity**
- PLAIN: The prompt-response history treated as a resonant cavity: the same prompts recur across time (the standing wave), each era's answers ride on them (the deltas), and running the history backwards — present answers inverted against past ones — shows exactly where thinking drifted, improved, or regressed.
- PRECISE: Rectification method for alignment: embed prompt-response history, correlate matched prompts across eras (the timing gradient), invert correlation back to source turns, and extract per-prompt deltas (improvement / drift / regression). Regressions become rectification training pairs; the procedure re-runs after every training run. Pure software — embeddings and matmul on Zak's hardware, no photonic chips. Coined by Zak 2026-12-01.

**Scatter boost**
- PLAIN: Prediction spread across the whole pipes-and-paths web at once, instead of one pipe firing off one metric reading. The history of what worked tells the system where an ask or action is likely to land; the net scatters that prediction across every relevant path so the right one is already warm.
- PRECISE: The gain from running the inverse-history (cavity) analysis over successful action/project trajectories through neural-net analysis and optimization: a relevant-function model predicts path/action outcomes from inverted history rather than from live metric thresholds alone, and distributes (scatters) that prediction across the routing web. Coined by Zak 2026-12-01.

**AI Core as OS base**
- PLAIN: AI Core isn't an app on the system, and it isn't a layer you install afterwards either. You clone a distro that offers the right stuff and modify it — kernel setup, dependencies, system installs — so AI Core, its privileges and its agency are baked into the OS, the dashboard is the desktop, and AI Core holds full bare-metal control over the whole system from kernel level. It greets you, takes in your sensors, goals, intent and instructions, and every daily function (camera, calls, calendar, search, backup, updates, gaming) must be reachable by agents and scripts, not just by clicking. You only ever need AI Core, plus little launchers it fires when a process can't live inside the dashboard.
- PRECISE: Zak's decision (2026-12-03 13:24, corrected 13:28): distro clone modified at kernel setup / dependency / system-install level; AI Core is a privileged system principal from first boot (privilege set + agency granted by the OS's own configuration, not per-action elevation; Zak's by-design holds — his sudo hand, red-pen — are owner-chosen locks inside that privilege map, held-but-visible). Dashboard = desktop environment and session, servable everywhere in its remote form. Then scripts/apps → AI seat, gated by the phone-level daily performance threshold (every registry function installed by the four-part test — backend pipe, state read, receipt, dashboard surface — callable by voice, text, and in-app; floor latency ≤1s local; seat first-token ≤2s class; a scripted daily battery passed with zero GUI-only steps). Spec: research/pi5-portable-5g-node/ai-core-as-os-base-SPEC-20261203.md.
