# 02 — Router and Pipes

## The core idea

A phrase router sits in front of every model. Most household asks have a known shape; the router recognizes the shape and hands the ask to a deterministic pipe (a script) that answers or acts exactly. Models only see what the router cannot cover. This inverts the usual design — generation is the fallback, not the default.

## Route classes

### Exact routes for world-changing actions

Anything that changes the world — lights, locks, announcements, recordings, service restarts — routes on exact or tightly-templated phrases only. A near-match must never fire an action. The cost of a missed action is a repeated sentence; the cost of a wrongly-fired action is trust, and possibly safety. Bias hard toward precision here.

### A guarded loose tier for read-only asks

Read-only questions (status, counts, "when did…", "how much…") may use looser matching — normalized text, keyword families, small-model classification — because a wrong answer is recoverable and visible. Guard it anyway: the loose tier may only call read-only pipes, and its answers come from real records, formatted by template or lightly phrased by the quick tier.

### Conversational fall-through

Text that merely *looks* like a phrase ("show me what you mean by that") is not an action request. Keep an explicit not-a-route class for phrase-like conversation so the router learns to ignore it rather than forcing it into the nearest route.

## Near-miss logging — learning without self-modification

Every near-miss (an ask that almost matched, or matched nothing but had a recognizable shape) is tallied into a miss table: pattern, count, first/last seen, example asks, suggested route. Periodically the table is rendered as a human-readable refinement list.

**The red-pen rule: the miss table never changes routing by itself.** A pattern, however frequent, is inert until a human approves it and someone edits the route table by hand. Automatic self-modification of routing is how a helpful system quietly becomes an unpredictable one. The miss table is familiarity data and a proposal queue — nothing more.

## Doors and parity

The local assistant typically has more than one door — voice and text chat are the common pair. Rules:

- Both doors feed the **same** router and the same pipes. A capability that exists on one door exists on the other, or the gap is a known, logged defect.
- Identity and policy may differ by door (a spoken ask in a shared room is not the same trust context as a typed ask from the user's own account), but routing coverage must not.
- Test both doors after any router change; door drift is a recurring failure pattern.

## The soft-fail spine

The most important behavior in the whole system:

- When an ask is **record-shaped** — it clearly asks about a record the system keeps (a count, a time, a state, a history) — but no pipe covers it yet, the answer is an honest one: the ask is **logged, and there is no record for it yet**. Never invent the number.
- That logged miss joins the uncovered-asks list, which is the development backlog. Soft fail is not a dead end; it is a promise with a paper trail.
- When an ask is outside the map entirely, say so plainly and log it the same way.

A system that fails soft like this can be trusted at damn near 100% within its map, because its map's edge is visible. A system that confabulates at the edge poisons trust in everything inside the map too.

## Pipe discipline

- Each pipe does one thing, reads real records, and writes a receipt line (what was asked, what it did, what it returned) to its log.
- Pipes are plain scripts with no model dependency wherever possible, so the floor survives model outages, swaps, and bad updates.
- Pipe outputs that reach the user are short. Detail lives in the logs for whoever goes looking.
