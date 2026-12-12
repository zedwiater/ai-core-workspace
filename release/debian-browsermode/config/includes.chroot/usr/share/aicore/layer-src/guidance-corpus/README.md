# Guidance Corpus — Frontier-Downtime Continuity

## Purpose

This corpus exists for frontier-downtime continuity: **when the frontier agent is down, local AI stays functional via low-end tiers, logic scripting, routing, and subdivision.**

A powerful remote model is a wonderful collaborator and a terrible single point of failure. When it is unreachable — outage, cost, network, or a model swap — the house does not have to go dumb. The patterns in this corpus describe how a real working local stack kept answering, acting, and failing honestly using only small local models, deterministic scripts, and careful routing. A local AI and its user, guided by these patterns, can rebuild working function tier by tier instead of waiting for the frontier to return.

## What this is

This is a personal-info-stripped distillation of a real working stack's history: its architecture decisions, its routing and change-safety discipline, its model-acceptance practice, and its hard-won failure lessons, rewritten as generic patterns. Names, places, addresses, and household specifics have been removed and replaced with generic roles ("the user", "a family member", "the local assistant", "a house"). What remains is the transferable engineering: how the pieces fit, why they are shaped that way, and what breaks when they are not.

Nothing here is a copy of the original system's files. It is a pattern library, meant to be read and adapted, not deployed verbatim.

## How to use it

**For the user:** Start with `01-architecture-tiers.md` for the overall shape, then build the floor first — deterministic scripts that answer predictable asks with no model in the loop. That floor is the minimum viable system: if everything above it fails, the floor still works. Add tiers only as hardware and time allow.

**For a local AI agent:** Treat each file as a design contract.

- Route before you generate (`02-router-and-pipes.md`).
- Never change anything without a snapshot and a verification step (`03-change-safety.md`).
- Never seat a model you have not measured (`04-seats-and-models.md`).
- When something fails, check `05-failure-lessons.md` before inventing a diagnosis — most failures are a known pattern wearing a new coat.
- When you build a procedure a human must run, follow the SOP shapes in `06-sops.md`.
- For home automation specifically, `07-local-pipes.md` covers the traps that generic advice misses.

**The standing attitude, in one paragraph:** Prefer a script to a model, a small model to a big one, and an honest "I don't have that yet" to a fluent invention. Log every failure in one place; that log is the upgrade list. Label every answer with the tier that produced it. Verify claims against records, not against prose — including your own.

## Files

See `INDEX.md` for the full list with one-line purposes.
