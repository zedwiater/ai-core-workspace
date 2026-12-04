# AI Core

**A local AI that belongs to the machine it lives on — and to the
person who owns it.**

AI Core turns a plain Linux computer into a household machine that
knows what it is. When it wakes on a new system, it greets you,
censuses the hardware honestly, and forms only the tiers that
hardware can actually carry — from a script floor that answers the
predictable questions in milliseconds with no model at all, up
through seated local models where the machine earns them. It
routes every ask to the cheapest thing that can answer it
truthfully: a script, a record, a small model, a big one — and it
says "I can't" instead of inventing when nothing can.

The organizing measure is **functional relevance**: a function
exists only if it is relevant to this user, on this system, for
this purpose. Every failure the system notices becomes a record
(a delta) on its own improvement list, and its self-facts are
re-derived from live system state on a short cycle, so its
language cannot quietly go stale against its own reality.

## Three ways to take it

1. **CLI distro** — no desktop. For a headless box: greeter,
   census, router + script floor, semantic index, and a small
   status page, all as services. (`release/cli/`)
2. **AppImage** — one file. The desktop app + dashboard for a
   Linux you already have: download, make it runnable, run it.
3. **Full OS** — AI Core baked in at install level: its
   privileges and agency are part of the system from first boot,
   the dashboard is the desktop, and the owner's holds (their
   sudo hand, their red pen) stay held but visible. Two bases,
   one OS: **Arch** (Omarchy-derived) and **Debian 13**.
   (`release/arch/`, `release/debian/`, shared layer in
   `release/common/`)

## One system, several places

Your machine is canonical. The same dashboard serves read-only
mirrors and edge nodes (a spare laptop, a small cloud outpost)
over a private tailnet, so the system is reachable from anywhere
you are — while the record itself is born on your hardware and
stays there. Privacy is structural: this repo ships the
machinery; each install mints its own record locally, from its
own user, on its own machine.

## Reading this repo

- **Plain first.** Every load-bearing document carries a plain
  layer and a precise layer. The whole-release translator —
  plain language plus the plain→code map — is
  [release/TRANSLATOR.md](release/TRANSLATOR.md); each segment
  carries its own TRANSLATOR.md beside its code.
- **The release record** — what was built, the mirror receipts,
  and the named gaps:
  [release/RELEASE-20261203.md](release/RELEASE-20261203.md).
- **The design underneath** — identity, the Joy Calculator, the
  long trajectory:
  [docs/BIRTH-CERTIFICATE-PASSPORT.md](docs/BIRTH-CERTIFICATE-PASSPORT.md)
  and [docs/INSTRUCTIONS_PLAIN.md](docs/INSTRUCTIONS_PLAIN.md).

## Status — read this before the rest

**Pre-release.** All four segments were built and verified in a
fenced VM mirror of the author's own stack on 2026-12-03; the
receipts are in the release record, including the named gaps
(the Debian install image is built and content-verified but not
yet boot-tested; the dashboard's control backend is not yet
portable to a strange base). This repo has not been pushed
publicly: the push waits on a soak window (through 2026-12-09)
and the owner's first desktop launch. Nothing here is dressed
as shipped.
