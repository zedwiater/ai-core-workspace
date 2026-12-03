#!/bin/bash
# Crash -> delta hook (steal-list item 4, aligned per addendum §2).
# Shape only: a registry-function failure or app crash files a delta
# (function, tier, user intent, joy-gradient class) and routes the
# diagnosis: script-floor runbook -> local seat -> frontier agent.
# Outcome is receipted; a landed fix becomes an SOP in the registry.
# Upstream's auto-approving agent pattern does NOT transfer (§4).
set -euo pipefail
DELTA_DIR="${AI_CORE_DELTA_DIR:-/var/lib/ai-core/deltas}"
mkdir -p "$DELTA_DIR"
printf '{"ts":"%s","kind":"crash","function":"%s","tier":"%s"}\n' \
  "$(date -Is)" "${1:-unknown}" "${2:-floor}" >> "$DELTA_DIR/failures.jsonl"
echo "delta filed: $DELTA_DIR/failures.jsonl"
