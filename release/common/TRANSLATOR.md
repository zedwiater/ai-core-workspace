# TRANSLATOR — the shared layer (release/common) in plain language

## Plain layer

The common layer is the part of AI Core that is the same on every
base: the system user it runs as, the handful of services it
installs, the privilege rules that keep the owner's sudo hand and
red pen held-but-visible, and the scripts that greet, census, and
carry the script floor.

**Reality refresh (added 2026-12-03).** The system protects
itself from its own old language. Anything that states a system
fact — "what model is seated," "what tier this machine runs" —
used to be hand-written text, and hand-written text ages: a seat
gets swapped and the sentence stays behind, still sounding sure.
So every five minutes a small compiler reads the machine as it
actually is right now — the seats table, live health probes, and
the served model file's own embedded identity — and writes ONE
reality record. Every surface that states such a fact derives
its sentence from that record. On a machine with no seats, the
record says exactly that: no seats, the script floor carries
this machine. Nothing is ever recalled from stale language when
a fresh probe can be read instead.

## Plain → code map

| Plain words | Code |
|---|---|
| "the reality compiler" | `release/common/aicore-layer/libexec/reality.py` — seats table + `/health` + `/v1/models` probes + GGUF header parse (general.architecture / general.size_label); writes `$AICORE_STATE/reality.json` |
| "refreshed regularly" | `release/common/aicore-layer/systemd/aicore-reality.timer` — every 5 min, runs `aicore-reality.service` (oneshot, user `aicore`, NoNewPrivileges) |
| "the record" | `reality.json` in the state dir: `{compiled_at, cadence_s, mode, seats[], derived{seat_line, self_model_text}, text}` — every field group carries its own as-of |
| "installed with the layer" | `install-layer.sh` installs `libexec/reality.py` + `aicore-reality.service` + `aicore-reality.timer` alongside the other units (LAYER_INSTALL_OK units=5) |
| "the floor reads the record" | `release/cli/floor_runner.py` `do_status()` — the seat line derives from `reality.json` when present, with `reality_as_of` stamped |
| "the house original" | george-lab `loops/reality.py` (the full compiler: caps, cams, mirrors, drift deltas) — this layer file is its release form, same derivation core |
