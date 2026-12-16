#!/bin/sh
# Grade the router (structure record §15 acceptance properties) against
# real mock-tier processes, inside the aicore-build container on the PC.
# Receipts land in grading/router-grade/ (events.jsonl + grade-summary.json).
# The suite's own hygiene rule: unique ports per run, orphans reaped —
# a contaminated port table makes every receipt a lie.
export NIX_CONFIG="experimental-features = nix-command flakes
sandbox = false"
NP="github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41"
cd /src || exit 1
mkdir -p grading/router-grade
WORK="$(mktemp -d /tmp/router-grade.XXXXXX)"
nix shell "$NP#python3" "$NP#procps" --command python3 atoms/router/tests/grade_router.py /src "$WORK"
rc=$?
cp "$WORK/events.jsonl" grading/router-grade/events.jsonl 2>/dev/null || true
cp "$WORK/grade-summary.json" grading/router-grade/grade-summary.json 2>/dev/null || true
echo "router grade rc=$rc workdir=$WORK"
exit $rc
