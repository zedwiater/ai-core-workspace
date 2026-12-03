# TRANSLATOR — CLI segment in plain language, with the plain→code map

## Plain layer

The CLI distro is AI Core with no screen. You install it on a plain Linux
box and three things happen. First, a **greeter** walks the machine and
writes down, honestly, what it can and cannot do — on a small box with no
graphics card and no AI models, the answer is "the script floor," and it
says exactly that instead of pretending. Second, the **script floor**
answers the predictable questions with plain scripts — look something up
in the built-in guidance library, read back what the machine survey
found, check the system's status — in a few dozen milliseconds, and when
you ask something outside its map it tells you plainly that it can't,
rather than making something up. Third, a tiny **dashboard web page**
shows the same information to any browser or script that asks. The
guidance library that ships with it is the same corpus the full system
uses, so even with no internet and no AI model, the box can explain how
the system works and how to fix it.

## Plain → code mapping

| Plain phrase | Code |
|---|---|
| "the greeter walks the machine" | `release/cli/greeter.py` runs `source/core/census.py` and `source/core/survey.py`, then builds the index; systemd: `ai-core-cli-greeter.service` (oneshot) |
| "writes down what it can and cannot do" | census writes `state/expectations.json` + `expectations.md` (the expectation table); greeter adds `state/greeter.json` with the tier formed |
| "the script floor answers predictable questions" | `release/cli/floor_runner.py` — keyword router over census / survey / index / status / time / websearch |
| "look something up in the guidance library" | `release/cli/cli_index.py` — lexical TF-IDF index over `source/guidance-corpus/`, chunks split on `## ` headings, stored as `state/index.json` |
| "it tells you plainly that it can't" | floor_runner's `soft_fail` reply: outside the map + no seat installed = honest defer, never an invented answer |
| "a tiny dashboard web page" | `release/cli/dashboard_headless.py` — Python stdlib HTTP server on `:8100`; systemd: `ai-core-cli-dashboard.service` |
| "install it on a plain Linux box" | `release/cli/install-cli.sh [--prefix DIR] [--no-systemd]` → copies the headless pieces into the prefix (default `/opt/ai-core-cli`) and installs the two units |
| "tier-sliced payload, least bloat" (addendum §2.5/§2.6) | the installer copies 4 core modules + the corpus + 4 CLI modules only; no GPU stack or seat weights are pulled when census finds no GPU/models |
| "§3 threshold numbers" | **PROPOSED** figures (Zak's red pen): floor latency ≤1 s, seat first token ≤2 s — used as comparison labels only, never as ratified gates |

## Reality refresh (2026-12-03)

The CLI segment carries the reality-refresh default: `libexec/reality.py` (from the common layer) compiles a reality record from live probes on the `aicore-reality` timer, and the floor runner's status derives its seat line from that record (`floor_runner.py` `do_status()` reads `state/reality.json`, stamps `reality_as_of`). On floor hardware the record honestly reads: no seats installed — the script floor carries this machine. Proven in the guest 2026-12-03: compile wrote the floor record; `floor_runner.py status` returned the derived line.
