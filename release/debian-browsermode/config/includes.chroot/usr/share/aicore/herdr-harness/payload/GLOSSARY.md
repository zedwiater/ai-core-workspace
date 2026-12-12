# GLOSSARY — AI Core OS (base payload)

The single source of truth for AI Core OS terms on this machine.
Every entry is bilingual: a PLAIN line a human can read cold, and
a PRECISE line the AI runs on. Use terms exactly as defined here.
This is the BASE glossary that ships with the OS; a machine's
owner may extend their own copy — the shipped copy carries no
other install's private vocabulary or history (profile scrub,
browsermode6).

## AI Core
- PLAIN: Software that gives any hardware a home AI that is relevant to its user and its environment.
- PRECISE: A software and wetware hub/conduit that optimizes functionality and relevance in the reality it is installed in. It works through flow, delay, and timing controls plus expectation setting; degradation is graceful per task, never to zero.

## The .cpp / packet
- PLAIN: The starter kit handed to a model the moment it launches, so it wakes up knowing the rules instead of guessing.
- PRECISE: The launch packet: wrapped tenets, floor DNA, tour, per-tier pipes and paths with base equivalents and fallbacks, guidance tiers, and the probe-learn-log seed command. The .cpp is the giver; the model is the receiver.

## Conduit
- PLAIN: The launcher that wakes each model the same careful way every time — packet composed, machine checked, receipt written.
- PRECISE: conduit_control (C++17, stdlib only): reads a seat table (seats.json), composes each seat's applied packet (packet + this glossary, SHA-256 recorded in the launch receipt), fit-checks the host (hostname, model file, free RAM ≥ model × 1.15), then launches or execs the seat's llama-server. It has no kill/evict operation; a pinned seat is refused by --launch and started only by its own unit's --launch-exec.

## Seat
- PLAIN: A model given a place to sit and a job — it wakes with its packet and answers from that seat until stood down.
- PRECISE: A configured model instance (weights + runtime + packet + port) recorded in a seat table and supervised as a unit. A seat is seated by the crawl order: sized against the measured hardware before it is promised.

## Always-seat
- PLAIN: Every install gets a model, even a small one on modest hardware — the machine is never without its resident brain.
- PRECISE: The bundled floor-class model (this image: Qwen2.5-0.5B-Instruct Q4_K_M) served on loopback by llama-server from first boot, sized by the headroom grade; larger viable classes are recorded in seat-choice.json and may be fetched by the net-puller payload mode on installed systems.

## Tier
- PLAIN: A rung of capability with its own patience budget — quick answers fast, deep answers allowed to take their time.
- PRECISE: A named service level (floor / quick / balanced / deep) with timeout budgets in loopconfig.json (tiers.*), adjustable by the owner via aicore-adjust or the dashboard. The patience gradient: quick ≤ ~10 s, thoughtful ~40 s+ with progress shown, simple answers from weights or the floor.

## Floor (script floor)
- PLAIN: The deterministic scripts that answer the predictable asks with no model at all — the part that never goes to zero.
- PRECISE: floor.py's fixed ask map (time, date, hostname, disk, uptime, registered voice commands) plus the deterministic pipes; a floor miss is an honest soft-fail (a defer), never an invented answer.

## Crawl
- PLAIN: The install's first walk over the machine: see the hardware, fit the drivers, size the model, then build the index.
- PRECISE: The greeter's stage order — census (detect) → driver conformance → headroom grade + seat sizing → index → loops. Sizing never waits on the index; loops are configured only against hardware actually found.

## Census
- PLAIN: The measurement of what this machine actually is: threads, memory, devices, runtimes.
- PRECISE: census.py's effective-capacity probe (cgroup-aware threads/RAM, GPU inventory, runtime/model inventory) emitting expectations.json/md — the expectation table every later promise is graded against.

## Conformance
- PLAIN: Fitting the system to the hardware that was found, not the hardware the designer had.
- PRECISE: conformance.py's stage: per device class, the PCI id and the driver the kernel actually bound, plus the graded GPU path selection (rocm / nvidia / cpu-basic) written to conformance.json. A present device with no driver bound is named, never assumed away.

## Headroom
- PLAIN: How much machine is left over after the machine's own needs — loops and models are sized to fit inside it.
- PRECISE: headroom.py's conservative grade (effective threads, RAM, CPU/disk probes) that seeds loopconfig.json: video only at high grade, live transcription only at high grade with ≥8 threads, otherwise timelapse/queued.

## Loop
- PLAIN: A small worker that keeps doing one job on a cadence — recording, transcribing, refreshing — and writes down what it did.
- PRECISE: A cadenced service leg (camera, audio, transcription, dwell, rollup…) configured in loopconfig.json, graded by headroom, whose every cycle lands in the delta stream. Loops are adopted by the owner (PENDING-ADOPTION → ADOPTED) and adjustable afterward.

## Delta
- PLAIN: The running diary of what happened — every failure, capture, transcript, and change, one line each.
- PRECISE: An append-only JSONL record under /var/lib/aicore/deltas/ (kind, source, note, ok). The delta stream is the upgrade backlog and the history every surface reads; a claim without a delta (or its artifact) is not a receipt.

## Receipt
- PLAIN: The artifact that proves a thing happened — the file, the hash, the log line — not the sentence claiming it.
- PRECISE: Verification at the place the claim is about: read back the written bytes, compare the hash, read the service's own state. Reports name what was verified, where, and what was not verified.

## Greeter
- PLAIN: The first-run guide that sets the machine up and leaves the owner's few steps clearly marked.
- PRECISE: greeter.sh + the first-boot battery: runs the crawl, seeds loopconfig/seat table/network tier, writes the START-HERE notice, and records the setup record the dashboard's Setup tab renders. Greeter configuration is semi-permanent — everything stays modifiable from loopback or CLI, deeper knobs below the greeter layer.

## Expansion
- PLAIN: Growing the machine — a camera, a recorder, a new loop — by walking a tab's own add path, not by editing files.
- PRECISE: The dashboard pattern (browsermode6): every capability tab is an expansion surface carrying its add/adjust controls; configuration lands in expansions.json / loopconfig.json with a change-ledger entry, and the collector re-probes so the surface shows the capability live or says why not.

## Profile scrub
- PLAIN: The shipped OS carries nobody's household — no names, no other machine's paths, no sample state from somebody else's install.
- PRECISE: The build-time guard class: the image payload is scanned for personal names, private paths, device inventories, and narrative from any reference install; hits fail the build. Installed systems populate their surfaces from their own census/setup record only.
