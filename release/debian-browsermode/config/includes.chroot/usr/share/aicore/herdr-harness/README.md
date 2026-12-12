# PC Harness — the AI Core Herdr window on the canonical machine

Ported 2026-12-08 from the laptop harness (`../laptop-harness/`,
LAPTOP-HARNESS-20261206.md), same pane layout and behavior, with every
data source re-pointed at the PC's own live files — because this
machine is not a mirror of the system, it IS the system.

**What a person at the PC can do**

- `herdr --session aicore` — attach the AI Core window (workspace
  "AI Core - PC"). Rebuild/find it any time with `aicore-herdr`
  (idempotent — a second run prints "already built").
- Overview — greeting generated from this PC's own measured facts
  (greeter/census run on this box) + a live status stream.
- The nine tabs of spec §9.2/§9.7, in order — Crawl, Agent Work,
  Pipes & Loops, Tiers & Seats, Metrics, Telemetry, VMs, Deltas,
  Gate — each a read-only list pane over this PC's live sources:
  - Crawl — the CLI segment's survey of this machine + the
    dashboard census classes + semantic index coverage.
  - Agent Work — the herd from Herdr's own socket (agents, blocked
    first; pane inventory when no agent is reporting).
  - Pipes & Loops — the registry cards, read LIVE from
    `/var/lib/aicore/dashboard/registry.json` (the payload copy shipped
    here is a labeled fallback only). Type a number or part of a name
    and the card's config pane opens beside the list (explainer → SOP
    links → function/fix → editing note; read-only in v1, labeled so).
  - Tiers & Seats — this PC's measured expectations from its own
    greeter run (CLI segment state in `~/aicore-cli/state`), plus the
    dashboard collectors' live tiers/seats and seat lines quoted
    from the change ledger.
  - Metrics — router/quick-action/dwell usage tallies (tabs.json).
  - Telemetry — services, seats answering, Frigate/HA, held logic,
    reality record (status.json + tabs.json, ages shown).
  - VMs — the guest registry as vm_helper reports it (lab, archlab,
    pcclone, lapclone — real on this machine).
  - Deltas — the failure/uncovered-ask stream by joy-gradient class.
  - Gate — the Phase 7 gate read DIRECTLY from
    `/var/lib/aicore/dashboard/gate.json`, the source of truth itself.
    No mirror exists on this machine because none is needed.
- `aicore-explain <name|term|question>` and `aicore-floor status` in
  any terminal (installed into `~/.local/bin`).
- `http://127.0.0.1:8100` — the CLI segment's own small loopback web
  dashboard. The full dashboard stays at `http://127.0.0.1:8099`.

**Layout**

- `harness/` — the pane/explainer modules (stdlib Python only),
  PC-adapted in `common.py` (live registry + gate paths, plus the
  collectors' tabs.json / status.json / census.json loaders),
  `overview.py` (PC greeting/doors), `tab_gate.py` (direct read),
  `tab_tiers.py`, `tab_pipes.py`, `explain.py`, `config_pane.py`
  (source labels), and the nine-tab additions `tab_crawl.py`,
  `tab_agents.py`, `tab_metrics.py`, `tab_telemetry.py`,
  `tab_vms.py`, `tab_deltas.py`.
- `payload/` — `GLOSSARY.md`, `registry.json` + `STAMP.json`
  (fallback copy + its provenance), `herdr-config.toml` (provenance
  copy of this PC's house config). No `herdr` binary ships in this
  tree: the PC's `/usr/bin/herdr` IS the pinned reference
  (v0.9.5, sha256 0523d5773df6452b8e990134d5cc48105f9e6176329567633ab8aefc32ad79b8),
  and `aicore-herdr` finds it on PATH.
- No `mirror/` directory: the gate is read from its own file.
- `aicore-herdr` — the idempotent window launcher (workspace label
  "AI Core - PC"). If the full nine-tab layout exists it prints
  "already built"; if an older partial layout exists it closes it
  and rebuilds whole, saying so.
- `setup-on-pc.sh` — the whole PC install, user-level, no sudo. The
  CLI segment installs from the PC's own worktree `~/ai-core-cli-wt`
  into `~/aicore-cli` (`--no-systemd`), then the greeter runs.
