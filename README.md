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

## The shapes

1. **Full OS** — AI Core baked in at install level: its
   privileges and agency are part of the system from first boot,
   and the dashboard is the desktop. Two bases, one OS: **Arch**
   (Omarchy-derived) and **Debian 13**. (`release/arch/`,
   `release/debian/`, shared layer in `release/common/`)
2. **CLI distro** — no desktop. For a headless box: greeter,
   census, router + script floor, semantic index, and the
   dashboard as a small web page, all as services, worked from a
   terminal — the harness is a **Herdr** window (Apache-2.0)
   hosting the CLI panes. (`release/cli/`)
3. **The web UI** — the dashboard is the main interface on every
   shape: served by the machine itself on loopback, it carries
   the pipes, the seats, the config, and the Phase 7 gate as
   tabs you edit in place. Read-only mirrors of it serve edge
   nodes (a spare laptop, a small cloud outpost) over a private
   tailnet.

*Legacy:* the GTK desktop client (the old AppImage) is retired —
frozen in git history, no longer the front door. A killable tray
shell may return later; it is not the load-bearing piece.

## How it installs

The OS shapes install from their image — a preseeded
unattended install, or an interactive one — with the AI Core
layer laid down as part of the system, not added after it. The
CLI distro's installer lays the same shared layer on a headless
box. Either way, what happens next is the same: the machine
boots into its greeter, and the first-run crawl forms the
system this particular box can carry. Updates arrive the same
way the install did — as a new layer, verified against the old
one, never as a silent mutation.

## First run: the crawl

When AI Core wakes on a machine it has never seen, it does not
promise anything first. The greeter runs a census — hardware,
memory, models already present, so the tiers formed are the ones
this box can honestly carry — and a survey crawl: devices,
services, network position, cameras, a home-automation hub. The
crawl writes what it found as registry cards and turns it into
a suggestion list: which pipes and paths this pattern would
build here, each with its reason and its one-step hookup. A
thing that is absent gets no suggestion — absence is recorded,
never papered over. The same pass builds a semantic index over
the guidance corpus, so even the script floor can explain the
system it is running. The crawl in code:
[source/core/survey.py](source/core/survey.py); the greeter's
map: [release/cli/TRANSLATOR.md](release/cli/TRANSLATOR.md).

## Privilege: baked in, holds visible

The OS shapes install AI Core as a system principal — its own
user, services, and state — not as an app asking for elevation
later. The privilege map is two small files anyone can read:
[release/common/aicore-layer/sudoers/aicore](release/common/aicore-layer/sudoers/aicore)
and
[release/common/aicore-layer/polkit/49-aicore.rules](release/common/aicore-layer/polkit/49-aicore.rules).
The only grant in them is restarting AI Core's own dashboard
and floor units. Two holds stay the owner's, by design and in
the open: **general sudo is the owner's hand** — no rule grants
it — and **publishing, the red pen, has no grant at all**.

## Standard pipes and paths

Every install gets the same five services from the shared
layer: `aicore-greeter`, `aicore-census`, `aicore-floor`,
`aicore-dashboard`, and `aicore-reality` (the reality compiler,
on a five-minute timer). Paths are namespaced the same
everywhere: programs in `/usr/libexec/aicore`, config in
`/etc/aicore`, state in `/var/lib/aicore`, shared data in
`/usr/share/aicore`. The script that lays them down:
[release/common/aicore-layer/install-layer.sh](release/common/aicore-layer/install-layer.sh);
the layer in plain language:
[release/common/TRANSLATOR.md](release/common/TRANSLATOR.md).

## Reaching the machine: tailnet + keys

Serving stays local by design; the sanctioned way off the box
is a **tailnet**. The setup plan
([source/core/setup.py](source/core/setup.py)) offers it as a
step: install Tailscale, then `tailscale up` — the owner
authenticates in their own browser; the app cannot and should
not do that part. Key access is verified, never assumed: the
box generates its own ed25519 key, and pairing an agent means
the owner pastes the agent's public key, reads its **SHA256
fingerprint** back, and only then writes it — the pairer
installs that one key into `~/.ssh/authorized_keys`, restricted
to tailnet source addresses. Trust is carried by the owner
between boxes, never generated silently.

## Protection: the AI, the system, the owner

Protection runs in three directions. **The system:** the
privilege map above is the whole grant — AI Core can restart
its own units and nothing else; every configuration change
made through the dashboard passes a change desk that snapshots
the file before the write, verifies it after, auto-reverts on
failure, and writes every touch to an append-only ledger.
**The owner:** the record is born on the owner's hardware and
stays there; mirrors are read-only; remote access rides the
owner-authenticated tailnet with fingerprint-verified keys;
publishing stays behind the owner's red pen, which has no
grant at all. **The AI itself:** its self-facts are re-derived
from live system state on a five-minute cycle, so it cannot
quietly drift into believing stale language about itself;
every failure it notices becomes a delta on its own
improvement list rather than a thing it hides; and when
nothing on the box can answer truthfully, it says so — an
honest "I can't" instead of an invention, with a web search
behind a slow seat so a hard question degrades to a sourced
answer, not a dead end.

## Semi-independent, by hardware aptitude

AI Core is semi-independent: it runs on its own hardware, for
its own household, without asking a cloud for permission — and
what it can do alone is set by the census, honestly, per box.

- **Every box** gets the script floor (the predictable asks,
  answered in milliseconds with no model at all), the semantic
  index, and the web-search leg. Offline, the floor and the
  local record still answer; the narrowing is stated, never
  hidden.
- **A small laptop-class box** (a few threads, integrated
  graphics) earns one conversation seat on CPU: one model task
  at a time, answers that take seconds to a minute, no vision
  tier. The web leg stands behind the seat when the seat is
  too slow.
- **A desktop with a real GPU** carries a resident
  conversation seat, a deeper seat on demand, and a vision
  tier where the cameras and the card can carry it.
- **A headless board** runs the floor and the CLI harness,
  and seats a model only where its census earns one.

Above its tier, a box does not fake it: it reaches the web,
defers to the canonical machine over the tailnet, or says
"I can't" — in that order, and out loud.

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

**Coming soon.** This release is not out yet — it goes up
here as it hardens. The segments were built and verified in a
fenced VM mirror of the author's own stack on 2026-12-03, and
the Debian track has since closed its install chain: fresh
preseeded installs pass unattended on **both** firmware doors
(UEFI and BIOS), and the installed system boots with Secure
Boot enforcing (test record, 2026-12-04). Not yet tested: the
interactive (non-preseeded) install. The owner's first desktop
launch happened on 2026-12-04 and ran clean; the surfaces were
re-ruled the same day — web UI and Herdr harness lead, the
AppImage retired. Named gaps, not hidden: the dashboard's
control backend is not yet portable to a strange base, and the
dashboard's bind default is still being moved to loopback.
This README is posted ahead of the release it describes —
the work goes up here as it hardens. The release itself
lands after the soak window (through 2026-12-09) and the
translator pass. Nothing here is dressed as shipped.
