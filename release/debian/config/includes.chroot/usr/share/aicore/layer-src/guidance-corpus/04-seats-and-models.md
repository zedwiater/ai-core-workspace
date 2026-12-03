# 04 — Seats and Models

## The seats-table pattern

Every local model runs as a **seat**: a server process on its own port, started from a model file on disk. One file — the seat table — describes every seat:

- seat name and role (quick tier, deep tier, vision organ, embedding organ, coder, …)
- which machine it lives on
- the exact model file it runs
- its port and how it is launched (service unit or launcher)
- its real context size and key runtime flags
- a **pinned** flag for the resident seat that must never be disturbed
- the packet (standing system prompt / rules file) it wakes up with

One table, whole fleet. Anything that needs to know "what is running where" reads the table; anything that changes the fleet edits the table.

### A swap is a small, provable ceremony

1. Edit the one seat's entry in the table (through the change cycle in `03-change-safety.md`).
2. Restart **that seat only**.
3. Verify health: the seat's health endpoint answers.
4. Verify reality: ask the seat one real question, with its packet in place, and confirm a real answer comes back. Health alone is not proof — a server can be up and useless.
5. Log the swap in the swap ledger.

A launcher should refuse to disturb a pinned seat, check fit before starting anything (right machine, model file exists, packet and glossary present, free memory comfortably above the model file's size), and treat an already-answering port as a seat to prove, not a seat to duplicate. There is deliberately no "kill everything" operation in the pattern.

### Packets: models wake up knowing the rules

A seat launched bare wakes up guessing. The launcher reads the seat's packet — the standing rules, a map of the system, and the shared glossary of terms — and hands the combined text to the model as its system layer at launch. A missing glossary fails the launch as loudly as a missing model file: a model without the shared language is a different failure than one that does not start, and both are failures.

Ship a **translator document** with any load-bearing program: the same system described twice — once in plain language anyone can read cold, once as a plain-to-code mapping — so a human or a different AI can enter from either side.

## Model acceptance: a measured battery, not a vibe

No model takes a seat on reputation. Acceptance is a battery run against the candidate in the seat's real configuration:

- **Bare-battery first**: factual and household questions asked with no scaffolding, to measure what the weights actually know and how they fail. Fluent invention on bare questions is disqualifying for a resident seat, however charming the prose.
- **In-stack battery**: the same class of questions with the packet, hold layer, and tools in place — the configuration it would actually serve in.
- **Zero-tolerance fact classes**: some categories must be right every time or caught deterministically — household safety facts, people's identities and relationships as recorded, the system's own state. A candidate that repeatedly loses on a zero-tolerance class does not get coached forever; see the graduation rule below.
- **A filed verdict**: the result is written down — accepted, accepted for a lesser tier, or rejected, with the battery evidence attached. "Seems good" is not a verdict. Rejected candidates stay documented candidates; a future version may be re-measured.

The acceptance standard is functional, not sentimental: the goal is a local model that works within this system — its hardware, its records, its tiers — as reliably as a frontier model, only slower. Until a candidate earns a seat at high confidence, do not churn the resident seat; seat pressure per experiment is how stability dies.

## Training lessons (as patterns)

- **Audit the corpus before compounding it.** Fine-tuning on transcripts that include the model's own earlier outputs teaches the model its own machinery's lines — scaffolding text, tool-call narration, self-references — as if they were conversation. Inspect and clean training data for machine-generated residue before every run, or each generation amplifies it.
- **Continue-training preserves; from-base reshuffles.** Continuing training on a working model tends to preserve its sticky, already-learned facts. Retraining from base reshuffles which facts stick — some previously reliable facts come back wrong. After any retrain, re-run the acceptance battery on the previously sticky facts specifically.
- **Graduation to a deterministic catch.** A fact that loses repeatedly in-context — the model keeps getting it wrong despite the record being in front of it — graduates out of the model entirely: it becomes a router catch or a pipe, answered by code from the record. Do not keep hoping weights will hold what they demonstrably drop.
- **Facts live in records, not weights.** (Repeated from `01-architecture-tiers.md` because training tempts everyone to forget it.) Training is for voice, judgment, and familiarity. Anything that must be *right* is an engram-style record with a route.
