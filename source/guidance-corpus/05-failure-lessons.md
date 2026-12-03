# 05 — Failure Lessons (Patterns, Not Stories)

Each pattern below cost a real system real trust or real time. They are stated generically on purpose: recognize the shape, not the anecdote.

## Simulated pulls

**Shape:** Fluent prose claims a check was run — a file read, a service queried, a camera viewed — when no tool actually ran. The prose is plausible because the model knows what the result *would probably* say.

**Counter:** Grade from the tool record, never from the prose. If a claim about the world has no corresponding tool call or log line behind it, it is unverified, whatever voice it is written in. Build status surfaces from records so this is mechanically checkable.

## Preamble-stop

**Shape:** A turn consists of a plan paragraph — "I'll check X, then Y" — and then stops. Zero tool calls. From the user's side it looks like agreement; nothing happened.

**Counter:** A plan with no action in the same turn is a failed turn. Watchdogs and reviewers should count tool calls, not intentions.

## Silent wedge

**Shape:** A turn dies silently after tool results come back — no answer, no error, the conversation just stops. Often a runtime or context fault, invisible to the user except as absence.

**Counter:** A watchdog on turn completion: if a turn opens and does not close within a bound, surface it. Silence must itself be a detectable event.

## Wrong-surface diagnosis

**Shape:** A one-line fault report compresses several surfaces into one sentence — the speaker used one surface, the observer read another, the fault lives on a third. A confident diagnosis is produced for the wrong surface: internally true facts, entirely irrelevant conclusion.

**Counter:** Before any diagnosis leaves the building, pin three things: which surface, whose account, which artifact. Pull that surface's receipts first. A true-but-wrong-surface report is a wrong report.

## One-surface state claims

**Shape:** A state that spans surfaces ("the game is running", "the camera is down", "the user is home") is declared *known* from a single surface's signal — one process list, one ping, one sensor.

**Counter:** Multidimensional confirmation: run a simple second check on an independent surface before calling a cross-surface state known. Every state-bearing record carries its confirmation status — one-surface *assumption* versus two-surface *known* — and downstream logic consumes the status, not just the state.

## Stale-fact graduation

**Shape:** Reference material ages: a retired service is still described as live, an old port is still probed, an old remedy is prescribed for a new stack — and the stale remedy actively fights the current system (for example, advising a restart of a retired server that would contend with its replacement).

**Counter:** When the stack changes, sweep every document, watchdog, and tour that describes it, in the same change. A watchdog prescribing a retired remedy is worse than no watchdog.

## Test-the-real-shape gap

**Shape:** A test battery passes, the change is declared proven — and the first real use fails, because the battery never sent the shape real use sends (for example, plain chat tested exhaustively, tool-carrying requests never tested, and the tool path needs a flag the plain path doesn't).

**Counter:** Batteries must include the door's real working shapes, especially the ugliest one. Proof is scoped to what was actually sent; say so.

## The never-silent spine

**Shape (the positive pattern):** Every tier writes its failures — exceptions, uncovered asks, wedges, verification failures — to **one** shared failure ledger, in one format, whether or not anyone is watching.

**Why it matters:** A watchdog process tails that ledger and can always send a break message to the user while the network is up — even when the failing component is the assistant itself. Failures that are logged are an upgrade list; failures that evaporate are just weather. Review the ledger on a rhythm, work it as a backlog, and classify entries by impact on the household's function and joy: fix the function-breaking ones first, and do not narrate the ambient ones.

## Two meta-rules that prevent most of the above

1. **Receipts outrank prose** — including the system's own prose about itself. When a claim and a record disagree, stop and name it, record in hand.
2. **Live state outranks carried summaries.** Anything carried from an earlier exchange is history until re-verified live. Present-tense claims need present-tense receipts.
