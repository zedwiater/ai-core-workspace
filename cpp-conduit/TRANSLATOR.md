# TRANSLATOR — conduit_control in plain language

This is the translator pass for `conduit_control.cpp`: the same system
described twice — once in plain language anyone can read cold, and once
as a map from those plain phrases to the exact functions in the code.
Enter from either side and reach the same understanding.

## Part 1 — What this program does, plainly

`conduit_control` is the doorkeeper for a small fleet of local AI
models. Each model runs as a **seat**: a server process on its own port,
started from a model file on disk. The program's one configuration is a
**seat table** (`seats.json`) that says, for every seat: which machine
it lives on, which model file it runs, which port it answers on, how
much context it really gets, whether it is **pinned** (never to be
disturbed), and which **packet** it wakes up with.

A packet is a starter kit: a text file holding the rules that never
switch off (the floor DNA), a map of the system (the tour), and the
guidance tiers that say how much leash the model has. The program does
not write the packet and does not keep a copy inside itself. At launch
it **reads** the packet file named in the seat table, reads the house
glossary the same way, staples the glossary to the back of the packet,
and hands the combined text to the model as its system layer. That is
the sense in which the .cpp is the *giver*: a model launched any other
way wakes up guessing; a model launched through this program wakes up
knowing the house rules.

The program has three working modes and one rehearsal:

- **Probe** (the default) — *look, learn, log; touch nothing.* It
  checks which seat ports are answering, how much memory and load the
  machine has, and which model files sit on the shelf. It compares
  what it sees against last time, writes down the differences, and
  publishes a small tour file describing the pipes and tiers as they
  stand. Probe mode never starts or stops anything.
- **Launch** — *seat one model and prove it.* Before starting anything
  it runs a **fit check**: the seat must belong to this machine, the
  model file must exist, the packet and glossary must both be present,
  and the machine must have free memory of at least the model file's
  size times 1.15. If the seat's port is already answering, it starts
  nothing — it proves the seat that is already running instead. A fresh
  seat is started detached, then proved: the health endpoint must
  answer, and the program asks the model one real question with the
  packet in place and checks that a real answer comes back.
- **Launch-exec** — *become the server.* For seats owned by a service
  manager (systemd), the program composes the packet exactly as launch
  does, writes a receipt saying what it is about to do, and then
  replaces itself with the server process. The service manager then
  supervises the server itself — restarts, lifetimes, and all — while
  the program's only trace is the receipt it left behind.
- **Dry run** — *rehearse.* Prints every seat's exact command line,
  packet, context values, and proof plan, and launches nothing.

Two guards are load-bearing:

- **The pinned seat guard.** A seat marked pinned in the table is the
  resident brain — the one that must never go down. Launch mode refuses
  a pinned seat before anything else, every time, and writes the
  refusal down. Launch-exec may start a pinned seat only because it
  *is* that seat's own designated launcher: after it hands over, the
  program no longer exists as a separate process, so no code path in it
  can ever disturb the seat it became.
- **The fit guard.** No seat starts unless it fits — right machine,
  files present, memory headroom real. A missing glossary fails the
  launch just as loudly as a missing model: there is no packet-only
  launch, because a model that wakes up without the shared language is
  a different failure than one that doesn't wake up at all.

**The no-kill design.** There is no stop, kill, evict, or unload
operation anywhere in the program. It can start a seat, prove a seat,
or refuse — it cannot remove one. If a port is already occupied, the
program treats the running seat as a fact to be proved, never as an
obstacle to be cleared. Stopping things is left to the service manager
and to the human.

**Receipts.** Every act and every refusal writes one line to a receipt
log (`seat_receipts.jsonl` for launches, `control.jsonl` for probes).
A receipt names the seat, the model, the port, the exact command, the
packet's and glossary's fingerprints (SHA-256) and sizes, the proof
result, and — for a proof — the latency and the first words of the
model's answer. A claim without a receipt is treated as unverified;
that rule is the program's whole theory of honesty, and it applies to
the program's own output first.

**What it does not do.** It does not supervise (the service manager
keeps restart duty). It does not act on the guidance tiers it reports —
classification is reported, never acted on. It launches only plain
local server seats on its own machine; daemon-managed seats (a router,
an Ollama seat) are described and recorded, never executed by launch
mode. And it never edits its own configuration: the seat table is read,
never written.

## Part 2 — Plain phrase → code

| Plain phrase | Where it lives in `conduit_control.cpp` |
|---|---|
| Stamp the time, for the log | `now_iso()` |
| Read a whole file into memory | `slurp()` |
| Is anything already listening on this port? | `port_open()` |
| Make text safe to put inside a JSON receipt | `json_escape()` |
| Which machine am I running on? | `hostname_str()` |
| Fingerprint a packet or glossary, so a receipt can prove which bytes were handed over | `Sha256`, `sha256_hex()` |
| Read JSON without any outside library | `JVal`, `JParser` |
| Load the seat table | `load_seats()` |
| Build the server command line for a seat | `compose_tokens()`, `join_cmd()` |
| Talk to a seat: health check, proof question | `http_req()` |
| Pull the model's answer out of its reply | `extract_content()` |
| Find a seat's packet file / glossary file | `resolve_packet()`, `resolve_glossary()` |
| Staple the glossary to the back of the packet | `compose_applied()` |
| Write one receipt line | `append_receipt()` |
| Look around, learn what changed, log it — touch nothing | `probe_mode()` |
| Print a context size honestly (a missing value is "carried, not invented") | `ctx_str()` |
| Rehearse every seat's plan, launch nothing | `dry_run()` |
| Fit-check, compose, start detached, prove, receipt | `launch_seat()` |
| Compose, leave an intent receipt, become the server | `launch_exec_seat()` |
| Decide which mode was asked for | `main()` |

Exit codes are part of the contract: 2 = no such seat / no seat table,
3 = pinned-guard refusal, 4 = wrong host, 5 = this kind is managed
elsewhere, 6 = fit failure (packet, glossary, model, or memory),
7 = start failure, 8 = proof failure, 9 = dry run found seats that
cannot compose, 10 = launch-exec refused an already-open port,
127 = the final handover itself failed.

## Part 3 — The terms this code runs on

The project's glossary is the single source of truth for its terms; the
full glossary stays with the deployment (its house-named entries are
local), and this section carries only the generic terms the code itself
operates on. Plain lines are quoted from the glossary, with the owner's
name generalized to match this directory's no-personal-data rule.

- **Receipt** — "Proof something actually happened — the log line, the
  screenshot, the read-back value — not a claim that it did." The
  program's output *is* receipts; refusals are receipted too.
- **Tier** — "A size of deployment matched to what the hardware in
  front of you can actually carry." The probe reports seats and
  guidance tiers against measured capacity; the fit guard is the tier
  idea enforced.
- **Floor DNA** — "The small set of rules that never switch off, even
  when almost everything else has failed." Carried inside every packet;
  the program's own version is that its guards never switch off either.
- **The .cpp / packet** — "The starter kit handed to a model the moment
  it launches, so it wakes up knowing the house rules instead of
  guessing." This program is the .cpp; composing and handing over the
  packet is its central act.
- **Tour** — "The map of the system a launched model is handed — where
  everything is and which door to use for what." Probe mode publishes
  the tour; the packet carries it to the seat.
- **Fold / rollup** — "Periodically baking what the system has proven
  into the model itself, so it remembers natively instead of looking
  everything up." The probe log runs on a cadence ahead of the daily
  rollup, as part of its feed; the fold itself happens elsewhere.
- **Pipe / door** — "A named way into or out of a part of the system —
  a port, a feed, a service — with one job." A seat is a door; the seat
  table is the list of doors.
- **Red pen** — "The owner's approval pass. Nothing publishes, sends,
  or commits without it." The program holds no powers beyond its
  boundary: its probe tour states, in its own words, that it asks the
  owner (via the log) before anything beyond that boundary.
- **Translator pass** — "Every code push also ships a plain-language
  version, so anyone — person or AI — can understand the system without
  reading code first." This document is that layer for this code.
