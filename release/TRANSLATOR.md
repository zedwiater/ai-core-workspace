# TRANSLATOR — Whole release 2026-12-03, in plain language

## Plain layer

AI Core — the system that turns a plain Linux computer into a helpful
household machine that measures itself honestly, answers the everyday
questions with fast scripts, and only promises AI conversation where
the hardware can actually carry it — now ships in four shapes, and all
four were test-driven in a locked-down virtual machine before landing:

1. **No screen at all** (the CLI shape): for a spare box in a closet.
   It greets the machine, writes down what it can and cannot do,
   answers the predictable questions in a few dozen milliseconds, says
   "I can't" honestly instead of inventing, and shows a tiny status
   web page.
2. **The calm family base** (the Debian shape): the same system on
   Debian, the stable Linux the Raspberry Pi also belongs to, as a
   bootable install image with exactly 24 software packages — nothing
   rides along that no job uses — and the owner's locks visible in the
   design: the sudo key stays in the owner's hand.
3. **The home base** (the Arch shape): the same system on the polished
   Arch setup Zak's own PC runs, legally borrowed under its MIT
   license with credit kept, with the parts none of AI Core's 104
   registered jobs ever use flagged for removal — 1,041 of 1,284
   packages on Zak's PC — as evidence for his red pen, not as an
   automatic deletion.
4. **The one file** (the AppImage): download one file, make it
   runnable, run it — the desktop app plus dashboard, now also
   carrying the "new house" walkthrough and the carry-along handbook
   of how the system works, so a future user and their own AI helper
   can rebuild the useful parts even with no frontier AI to ask.

Three honest gaps are named, not hidden: the dashboard's control
buttons still reach into a house module holding a private token, so
that one piece stays home for now; the Debian install image was built
and inspected but has not yet been booted end-to-end; and the fancy
desktop shell was not exercised in the headless test machine. All the
speed and capability numbers are proposals until Zak marks them. And
this release stays on the local machine: **no push** until the Phase 7
gate closes — the soak running to 2026-12-09, Zak's own look at the
live dashboard, and the first real desktop launch.

## Index — plain claim → segment translator / code

| Plain claim | Where it is proven / written down |
|---|---|
| "No screen at all: greeter, honest floor, tiny status page" | `release/cli/TRANSLATOR.md`; code `release/cli/` (greeter.py, floor_runner.py, cli_index.py, dashboard_headless.py, install-cli.sh, 2 units) |
| "Floor answers in a few dozen milliseconds; index over the handbook" | CLI segment receipts: 18–29 ms; 50 chunks over the 9-file corpus (see `release/RELEASE-20261203.md` §verdicts) |
| "Calm family base: Debian, 24 packages, owner's locks visible" | `release/debian/TRANSLATOR.md` (covers `release/debian/` + `release/common/`); manifest `release/debian/config/package-lists/aicore.list.chroot`; layer `release/common/aicore-layer/` |
| "Debian image built; not yet booted" | ISO 412,090,368 B, sha256 ef4dc41946dd37f0f0785ca112ec5aed4f852b7ecdf26a4aa7a9c2d6b6399985; boot smoke NOT run — open item in `release/RELEASE-20261203.md` |
| "Home base: Arch/Omarchy donor, 7 ideas stolen legally" | `release/arch/TRANSLATOR.md`; `release/arch/STEAL-LIST.md` |
| "1,041 of 1,284 packages flagged, nothing removed" | `release/arch/strip-classification.csv` (1,284 rows); method + limits in the Arch segment release note |
| "The one file: app + handbook inside, 296 tests pass" | AppImage segment translator (VM paperwork, release-20261203/appimage/TRANSLATOR.md); artifact `AICore-x86_64.AppImage`, 39,056,576 B, sha256 a01cf8d07d13d320bdbc81ddd2213e42a431c84ee82269d7261104b2af45cf35 — artifact only, no repo changes |
| "Control buttons stay home (house token module)" | serve.py → control.py → george_lights; open item 1 in `release/RELEASE-20261203.md` |
| "Fancy desktop shell not exercised in the test machine" | Quickshell leg — open item 3 in `release/RELEASE-20261203.md` |
| "Numbers are proposals" | Spec §3 thresholds flagged PROPOSED in every segment translator and in `release/RELEASE-20261203.md` |
| "No push until the gate closes" | Phase 7 gate note in `release/RELEASE-20261203.md` (soak to 2026-12-09 + Zak's look + first launch) |
