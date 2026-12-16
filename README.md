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
truthfully: a script, a record, a web search, a small model, a
big one — and when a seat can't answer in time, the web search
answers instead of a timeout. It says "I can't" instead of
inventing when nothing can.

The organizing measure is **functional relevance**: a function
exists only if it is relevant to this user, on this system, for
this purpose. Every failure the system notices becomes a record
(a delta) on its own improvement list, and its self-facts are
re-derived from live system state on a short cycle, so its
language cannot quietly go stale against its own reality.

## The current line: the modular flake OS

Since 2026-12-14 the build line is a modular flake OS
(`flakes/`). One thin NixOS base; everything else — every tier,
path, device, network leg, app and loop — is a named block in a
registry, and **the registry is the config**: the base is
generated from `flakes/registry.nix`; adjustments happen by
editing the list and regenerating, never by editing a running
system. An experiment is a block added to a composition; delete
it from the list and the base is exactly as it was. A block whose
state cannot be seen from the registry fails the design's test
even if it functions.

- **62 blocks in 9 categories**, all passing their atom grades.
  The table of contents is `flakes/FLAKE-REGISTRY.md`.
- **One standard set, three node classes** (design record §18):
  nodes differ only by named adjustments — tiers, loops, paths,
  pipes — never by forked flakes. The PC runs the full spread
  and feeds the others; a laptop-class node is a low-tier remote
  console plus a light OS on the same set; Pi-class remote
  nodes are design-stage.
- **Compositions in the tree:** `pc` (the full PC spread),
  `pc-sdb` (the dual-boot probation variant, below), and `vm`
  (the staging guest — the graded test bed: 8/8 containers and
  8/8 service rings at its last grade).
- **The router** — an always-seated arbiter and quick-action /
  web executor that works beside the big model (invoked last,
  holding all equipment) — is built and graded 8/8 as blocks
  (`flakes/atoms/router`, `flakes/atoms/task-router`),
  registered in the registry (62 blocks), and wired into the
  pc-sdb install (`aicore.blocks.router.enable` with its CPU
  plan), which was installed on the extra SSD on 2026-12-16.
  It is also packaged as a drop-in OCI container
  (`aicore-router:20261216`) — built, smoke-tested, and staged
  with the deliverables on the build machine, so it can be
  loaded and run without a rebuild. Its first live systemd
  plug-actuation grade is still owed, at that install's first
  boot.
- **Images:** the current PC-composition build,
  `aicore-flake-os-20261215.iso`, lives with the deliverables on
  the build machine. Install paths: `flakes/INSTALL.md` (the
  NVMe endgame) and `flakes/INSTALL-SDB-DUALBOOT-PLAN.md` (the
  probation install now executing).
- **The design record** — every ruling behind this line,
  §§1–19b: `flakes/MODULAR-BASE-PROPOSAL-20261214.md`.

### The probation (§19)

The flake OS does not take the machine by assertion. By the
owner's ruling (2026-12-16) it installs on the PC's extra SSD —
the `pc-sdb` composition — **dual-booting beside the existing
Omarchy install, which stays intact and remains the default
boot**. It earns the whole machine by testing, on the owner's
verdict. The success condition, in the owner's terms: if the OS
is right, it replaces everything except backups and delta
records.

## The earlier line: baked bases (Arch / Debian / CLI)

The December release line baked AI Core into distro images:

1. **Full OS** — AI Core at install level, dashboard as desktop,
   on **Arch** (Omarchy-derived) and **Debian 13**
   (`release/arch/`, `release/debian/`, shared layer in
   `release/common/`).
2. **CLI distro** — no desktop: greeter, census, router + script
   floor, semantic index, dashboard as a small web page, the
   harness a **Herdr** window hosting the CLI panes
   (`release/cli/`).
3. **The web UI** — the dashboard, served by the machine itself,
   is the main interface on every shape; read-only mirrors serve
   edge nodes over a private tailnet.

*Legacy:* the GTK desktop client (the old AppImage) is retired —
frozen in git history, no longer the front door.

This line is complete as a record: batteries graded both bases
(Debian 30/31 with its one failure fixed in tree; Arch 25/28
with the Goose-on-installed-system defect named, not hidden),
and the owner's laptop runs its fix-all build today. The flake
line supersedes it as the build direction — per §17, the
encased container system is the design and the base/kernel is
an implementation detail.

## Privilege: baked in, holds visible

AI Core installs as a system principal — its own user, services,
and state — not as an app asking for elevation later. The
privilege map is small files anyone can read
(`release/common/aicore-layer/sudoers/aicore`,
`release/common/aicore-layer/polkit/49-aicore.rules`); the only
grant in them is restarting AI Core's own units. Two holds stay
the owner's, by design and in the open: **general sudo is the
owner's hand** — no rule grants it — and **publishing, the red
pen, has no grant at all**. The flake line carries the same
doctrine: install secrets are entered by the owner's hands at
first boot; no password exists in any image by design; the tree's
`flakes/secrets/` holds sops ciphertext only.

## Protection: the AI, the system, the owner

**The system:** the privilege map above is the whole grant;
configuration changes pass a change desk that snapshots before
the write, verifies after, auto-reverts on failure, and writes
every touch to an append-only ledger. **The owner:** the record
is born on the owner's hardware and stays there; mirrors are
read-only; remote access rides the owner-authenticated tailnet
with fingerprint-verified keys. **The AI itself:** self-facts
re-derived from live state on a short cycle; every failure it
notices becomes a delta on its own improvement list; and when
nothing on the box can answer truthfully it says so — an honest
"I can't" instead of an invention, with a web search behind a
slow seat so a hard question degrades to a sourced answer, not
a dead end.

## Semi-independent, by hardware aptitude

AI Core is semi-independent: it runs on its own hardware, for
its own household, without asking a cloud for permission — and
what it can do alone is set by the census, honestly, per box.
Every box gets the script floor, the semantic index, and the
web-search leg. A laptop-class box earns one conversation seat
on CPU; a desktop with a real GPU carries a resident seat, a
deeper seat on demand, and a vision tier where the cameras and
the card can carry it; a headless board runs the floor and
seats a model only where its census earns one. Above its tier,
a box does not fake it: it reaches the web, defers to the
canonical machine over the tailnet, or says "I can't" — in
that order, and out loud.

## Reading this repo

- **Plain first.** Every load-bearing document carries a plain
  layer and a precise layer. The whole-release translator —
  plain language plus the plain→code map — is
  `release/TRANSLATOR.md`; each segment carries its own
  TRANSLATOR.md beside its code. The flake line's documents
  (`flakes/FLAKE-REGISTRY.md`, the design record) are written
  the same way.
- **The flake line:** `flakes/` — registry, atoms,
  compositions, hosts, grading records, install paths, and
  the design record.
- **The release record** — what was built, the mirror
  receipts, and the named gaps:
  `release/RELEASE-20261203.md`.
- **The design underneath** — identity, the Joy Calculator,
  the long trajectory: `docs/BIRTH-CERTIFICATE-PASSPORT.md`
  and `docs/INSTRUCTIONS_PLAIN.md`.

## Status — read this before the rest

**Flake line (current).** 62/62 registry blocks carry passing
grades (the router pair's is its §15 acceptance grade, re-run
8/8 after the external-tier fix named below); the staging
guest stands at parity with the PC composition and is graded;
the current ISO was built 2026-12-15. The §19 sdb dual-boot
install executed on 2026-12-16 — kept files held aside
verified and restored, the variant installed on the extra SSD
beside the shipped composition, Omarchy intact and default. **No bare-metal boot of the flake OS has happened
yet**: the first boot is the owner's, with first-boot secrets
by his hands, and nothing on metal is claimed graded until
that boot and his verdict. The router's integration landed
with that install — registry rendered at 62 blocks, router
enabled in the pc-sdb composition, drop-in container built
and smoke-tested, and the external-tier fix in `routerd.py`
(a tier whose spec names no unit is observed, never actuated)
re-graded 8/8. Its live systemd plug-actuation grade is owed
at first boot. Named open items on this line: the atom
generators' install text still names the NVMe path (a
generator-edit + re-grade pass is owed), and the laptop flake
variant is designed (§16/§18, console-first) but not yet built.

**Classic line.** The fix-all build was pushed 2026-12-14
(commit 5ee50ee). Still owed on its record: a Debian
re-battery on the pushed tree, and the Arch goose_link defect
(binaries absent on the installed system) stands open in the
Arch battery record. The owner's laptop runs this line's
Debian build and is healthy; its known failures (dictation,
a findable transcripts surface) are carried into the flake
line as composition requirements (§16b), not forgotten.

Nothing here is dressed as shipped. Where a claim has no
receipt yet, this README says so.
