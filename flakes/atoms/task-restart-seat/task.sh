#!/usr/bin/env bash
set -euo pipefail
U="${1:?usage: task-restart-seat <unit> [health-url]}"
URL="${2:-}"
old=$(systemctl --user show -p MainPID --value "$U" || echo "?")
echo "restarting $U (MainPID was $old)"
systemctl --user restart "$U"
sleep 2
new=$(systemctl --user show -p MainPID --value "$U" || echo "?")
echo "MainPID now $new"
if [ -n "$URL" ]; then
  ok=0
  for i in $(seq 1 15); do curl -s --max-time 3 "$URL" >/dev/null && { ok=1; break; }; sleep 2; done
  [ "$ok" = 1 ] && echo "health OK: $URL" || { echo "RECEIPT FAIL: health never answered at $URL"; exit 1; }
fi
[ "$new" != "0" ] && [ "$new" != "$old" ] && echo "RECEIPT OK task-restart-seat unit=$U pid=$old->$new" || echo "RECEIPT NOTE task-restart-seat unit=$U pid=$old->$new (check state)"
