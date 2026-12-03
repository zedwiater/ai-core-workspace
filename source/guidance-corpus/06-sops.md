# 06 — SOPs (Standard Operating Procedures)

## The three shapes

Every procedure in the system is filed under one of three nests, and each has the same skeleton: **symptom/purpose → receipts to pull → walked steps → verify**.

### Repair SOP

For when something is broken. Opens with the symptom as a user would report it, then the receipts that pin the surface (see wrong-surface diagnosis in `05-failure-lessons.md`) before any fix is attempted. Steps are ordered least-invasive first. Ends with the verification that proves the repair on the surface the user actually uses.

### Build SOP

For adding something new. States the design check first: does this fit the current architecture, or is it quietly reviving a superseded design? (A stack can pass every file check while implementing yesterday's plan — evaluate against the current design before building anything.) Then prerequisites, steps, and the same verify block.

### Adjustment SOP

For tuning something that works: a threshold, a route, a volume policy, a seat swap. The smallest of the three — the change cycle from `03-change-safety.md` (snapshot, apply, reload, verify, ledger) with the specific knob named.

## Surface truth: a deliverable is what the user will actually open

Before reporting anything as built, ready, or working, check the **actual artifact's first screen and first interaction** against what was asked for:

- A prototype is called a prototype. A module is not an app; a web page is not a desktop client; a pushed commit is not an installed, launched, answered question.
- If the target or scope is ambiguous, ask — one clarifying question is cheaper than a confident build of the wrong thing.
- Every report names what was verified, where, and **what was not verified**. The unverified list is not an embarrassment; it is the difference between a status report and a story.

## Receipts over prose

A done-claim needs the receipt at the place it claims:

- "Installed" → the artifact present on the target machine, at the claimed path, with size/version.
- "Fixed" → the failing case re-run and passing, on the surface where it failed.
- "Sent / published / submitted" → the confirmation from the destination itself.
- Files shipped to another machine → byte counts compared on both sides in the same operation; transfers can silently deliver empty files, and an empty script can exit successfully, so size is the receipt, not the exit code.

If the receipt does not exist, the claim is downgraded to match what the receipt does support.

## Walked SOPs only, for anything a human runs alone

A procedure the user must execute without the agent present — at a physical machine, in a recovery situation, under stress — must have been **walked end to end** at least once before it is handed over. Default to the most direct path on the user's own hardware (bare-metal paths over remote indirection) when both exist. An unwalked SOP is a draft; label it as one.

## Privileged steps belong to human hands

Anything requiring elevated privileges is supplied as exact commands for the user to run themselves, with the expected output described so they can confirm each step landed. The agent prepares, explains, and verifies afterwards; it does not collect or store the user's credentials, and it does not treat a past approval for one privileged step as a standing approval for others.

## Keeping SOPs alive

- SOPs are files, not app code — adding or fixing one never requires rebuilding anything.
- When a repair teaches something durable, the lesson is appended to the relevant SOP (and, if it generalizes, to the failure-lessons pattern list) in the same piece of work that fixed the fault. Undocumented fixes are loans against future confusion.
- When a design is superseded, its SOPs are retired or retimed in the same turn the decision lands — stale procedures are actively harmful, not merely untidy.
