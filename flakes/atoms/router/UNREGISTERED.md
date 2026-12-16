# STATUS — 2026-12-16: REGISTERED (the hold below is history)

The deliberate hold described below ENDED with the sdb install on
2026-12-16: the registry was rendered with  and
 in it (62 blocks), the registry check passes, and
the pc-sdb composition enables the router
(). The text below is the
2026-12-15 record of why the atoms landed unregistered, kept
for provenance — do not read it as the current state.

---

# router + task-router: landed UNREGISTERED on purpose (2026-12-15)

These two atoms are complete and self-graded, but they are NOT in
`registry.nix` yet. Consequence, stated plainly so nobody burns time on
it: **`nix build .#registry-check` on the root flake FAILS while these
atoms sit in `atoms/` unregistered** ("atom router on disk but not in
registry"). That is the deliberate state, not a breakage:

- The 06:00 VM staging (senior deliverable) grades the standard
  compositions. Registering an atom injects its module into EVERY
  composition via the root flake's atomModules — the router must not
  land in the staging guest mid-grade.
- Integration is one step, run when the staging report is in:
  `python3 tools/render_registry.py` (regenerates registry.nix +
  FLAKE-REGISTRY.md from the manifests), then re-run registry-check.
  The router module is inert unless `aicore.blocks.router.enable` is
  set, so registration alone changes no system's behavior; the
  router-lab composition (compositions/router-lab/) is where it is
  switched on and CPU-planned tonight.

Full receipts: `grading/ROUTER-BUILD-20261215.md`.
