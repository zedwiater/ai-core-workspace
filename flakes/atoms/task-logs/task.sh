#!/usr/bin/env bash
set -euo pipefail
U="${1:?usage: task-logs <unit> [lines] [user|system]}"
N="${2:-50}"
SCOPE="${3:-user}"
echo "# logs: $U (last $N, scope=$SCOPE)"
if [ "$SCOPE" = "user" ]; then journalctl --user -u "$U" -n "$N" --no-pager; else journalctl -u "$U" -n "$N" --no-pager; fi
echo "RECEIPT OK task-logs unit=$U lines=$N"
