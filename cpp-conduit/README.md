# cpp-conduit — the .cpp seat launcher

`conduit_control` is a single-file C++17 program (standard library
only) that launches local AI model seats and hands each one its launch
packet as it wakes. Read `TRANSLATOR.md` first if you want the system
in plain language; it maps every plain phrase to the function that
implements it.

## The design in five lines

1. A seat table (`seats.json`) is the only configuration: seats,
   models, ports, context, packets — nothing is hardcoded in source.
2. At launch, the program composes the seat's packet + the house
   glossary from files on disk and hands the combined text to the
   model as its system layer — the .cpp is the giver, the model the
   receiver.
3. Nothing launches without a fit check (right host, files present,
   memory headroom) and nothing is claimed without a proof (health
   endpoint + one real completion) and a receipt (hashes included).
4. A pinned seat is never launched, unloaded, or evicted by the
   fork/proof path; the program contains no kill operation at all.
5. For service-manager-owned seats, `--launch-exec` composes, leaves
   an intent receipt, and exec()s the server in the foreground, so
   the manager supervises the server itself.

## Files

| File | What it is |
|---|---|
| `conduit_control.cpp` | The program. Probe / dry-run / launch / launch-exec modes; see the header comment for the full doctrine and amendment history. |
| `seats.example.json` | A template seat table (pinned main brain, chat door, embeddings seat) with placeholder values. Copy to `seats.json` and fill in. |
| `packet-template.md` | The launch-packet structure as a fill-in template: seed command, role table, floor DNA, tour lookup table, guidance tiers, bilingual PLAIN/PRECISE layout. |
| `TRANSLATOR.md` | The translator pass: plain-language rendering + plain→code mapping + the glossary terms the code runs on. |

## Build and run

```
g++ -std=c++17 -O2 -o conduit_control conduit_control.cpp
./conduit_control [--config seats.json] [conduit-home]            # probe (default)
./conduit_control --dry-run --config seats.json [conduit-home]    # rehearse
./conduit_control --launch <seat> --config seats.json [home]      # seat + prove
./conduit_control --launch-exec <seat> --config seats.json [home] # become the server (unit ExecStart)
```

The conduit home (argument, or `$CONDUIT_HOME`) holds the seat
receipts (`seat_receipts.jsonl`), the probe log (`control.jsonl`), the
published tour, and the composed applied packets under `applied/`.

## How a deployment is configured

Three files, all read at runtime, none embedded in the source:

- **seats.json** — the seat table (schema in `seats.example.json`).
  Per seat: host, kind, model file, port, configured vs effective
  context (disagreements are flagged, never silently resolved),
  pinned flag, packet filename, flags, unit name.
- **the packet** — one markdown file per seat (structure in
  `packet-template.md`), named in the seat's `packet` field.
- **the glossary** — one markdown file for the whole table, named by
  the table-level `glossary_file` (a seat may override it). It is the
  project's single source of truth for terms and rides with every
  packet at composition time.

Relative packet/glossary names resolve against the seat table's
directory first, so each machine keeps its own launch copies beside
its table and every copy is verified by hash in the receipts.

## Flagged deployment details in the code (carried, not changed)

The repo copy is behavior-faithful to the deployment copy. Two things
a new deployment should know:

1. **No deployment paths in code constants.** Every filesystem path in
   the source is a system path (`/proc/meminfo`, `/proc/loadavg`,
   `/dev/null`), the loopback address, or resolved at runtime from
   `seats.json`, the environment (`CONDUIT_HOME`, `CONDUIT_MODEL_DIRS`,
   `HOME`), or the conduit home. Deployment paths belong in the seat
   table — keep them there.
2. **One watch list is compiled in.** Probe mode checks a built-in
   list of seat labels and ports (the deployment's original six
   doors). It is carried verbatim and flagged here rather than
   silently altered, because changing it would change what the probe
   reports; a future version should move it into the seat table.

One wording difference from the deployment copy: the probe's published
tour text says "the owner" where the deployment copy names its owner
by name — display text only, no behavior change (see the no-personal-
data note).

## No personal data

This directory ships structure and method only. Excluded by rule: the
live seat table, the real packets, the glossary itself (referenced as
the term base; a generic subset travels in `TRANSLATOR.md`), all
receipts and state, and all household data. The source was scrubbed of
personal names before publication (attributions now read "the owner");
seat and model names that describe system structure were kept.
