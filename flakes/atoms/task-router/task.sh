#!/usr/bin/env bash
# task-router — operator surface for the aicore router (atoms/router).
# The router's JSON response is the receipt; its event log is the trail.
set -euo pipefail
URL="${ROUTER_URL:-http://127.0.0.1:8077}"
cmd="${1:-status}"; shift || true
post() { curl -s --max-time 30 -X POST "$URL$1" -H 'Content-Type: application/json' -d "$2"; echo; }
case "$cmd" in
  status)   curl -s --max-time 10 "$URL/status"; echo ;;
  events)   curl -s --max-time 10 "$URL/events"; echo ;;
  ask)      post /ask "{\"text\": $(python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$*")}" ;;
  mode)     post /mode "{\"mode\": \"$1\"}" ;;
  pause)    post /plug/pause "{\"tier\": \"$1\", \"reason\": \"task-router\"}" ;;
  pull)     post /plug/pull "{\"tier\": \"$1\", \"reason\": \"task-router\"}" ;;
  restore)  post /plug/restore "{\"tier\": \"$1\"}" ;;
  cycle)    post /cycle "{\"tier\": \"$1\", \"reason\": \"task-router\"}" ;;
  rollback) post /rollback "{\"tier\": \"$1\", \"reason\": \"task-router\"}" ;;
  *) echo "usage: task-router status|events|ask '<text>'|mode <name>|pause|pull|restore|cycle|rollback <tier>" >&2; exit 2 ;;
esac
