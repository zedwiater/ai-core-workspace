# 03 — Change Safety

## The core idea

Any tool that can edit a working system — a dashboard, an agent, a script — must be able to undo every edit it makes, prove the edit worked, and show its work. Snapshot first, patch back always.

## The change cycle

Every change, no matter how small, follows the same five steps:

1. **Snapshot before write.** Copy the target file to a dated backup (`<file>.bak-<date>-<source>`) and, where the tree is version-controlled, commit the before-state. No snapshot, no write — no exceptions for "trivial" edits.
2. **Apply** the change to the live file.
3. **Reload** using the surface's own reload rule (see below).
4. **Verify after write.** Run the surface's verification: a health endpoint, a real request with a real answer, a rendered first screen — whatever proves the changed thing actually works, not merely that the file parses.
5. **Auto-revert on failed verification.** If verification fails, restore the snapshot, reload again, and record the revert. A failed change that stays in place "for now" is how stacks rot.

## The change ledger

Every change appends one row to an append-only ledger: id, timestamp, file, backup path, one-line summary, the helper note (below), and whether it was later reverted. The ledger is the answer to "what changed?" — asked by a human at midnight, it must answer completely. Never edit or prune the ledger; corrections are new rows.

## Writable roots — a server-side allowlist

A control surface (dashboard, API, agent tool) keeps an explicit allowlist of writable roots, enforced on the server side, never merely hidden in the UI:

- Code directories for the pipes and the local assistant's organs.
- The seat table (see `04-seats-and-models.md`).
- The router's plugin location.
- Automation and camera configuration files.
- Documentation and SOP files.

Everything else is read-only through the surface, full stop. Credentials never travel to a browser or a client; all privileged calls happen server-side, with secret files kept owner-only (mode 600).

## Per-surface reload rules

Different surfaces pick up changes differently, and the system must know each rule *before* applying a change:

- **Per-call scripts** (invoked fresh per ask): no reload needed.
- **Router / plugin code**: the hosting gateway must restart — and only after checking it is not mid-turn with a user.
- **Seat table**: restart only the affected seat, never the fleet.
- **Compiled standing logic** (the hold layer): takes effect at the next compile cycle; say so instead of restarting anything.
- **Service definitions**: reload the service manager, then restart the one service.

A change whose reload cannot be done cleanly right now must say so *before* it is applied, not fail mysteriously after.

## Propose-only surfaces

Some surfaces are never written directly by tooling:

- **Standing rules and policy files** are propose-only: the tool renders a proposed edit; a human approves it with the red pen; only then is it applied (through the same snapshot cycle).
- **Route-table changes** follow the same rule (see `02-router-and-pipes.md`): near-miss data proposes, humans dispose.
- **Anything privileged** (system-level installs, permission changes) is executed by the user's own hands from exact supplied commands — see `06-sops.md`.

## The coder-helper pattern

When a user picks something to adjust, a helper suggests the proper adjustment path — in this order:

1. **Deterministic first.** A registry maps each component to its SOP, its reload rule, and its verify command. The "proper path" is the walked path, looked up, not a guess.
2. **Model review second.** A local model may review a proposed diff and explain it in plain words — what it changes, what could break, what the verify step will show.
3. **Never autonomous.** The helper suggests; the human picks; the backend applies through the change cycle. The helper does not write code on its own authority.

## Redundancy of the control surface itself

The primary control surface runs on the main machine. Read-only mirrors (a second household machine, a small remote outpost) may serve status, labeled with their snapshot timestamp so staleness is visible. Writes happen on the primary only — one writer keeps the ledger honest.
