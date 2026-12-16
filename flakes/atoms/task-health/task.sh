#!/usr/bin/env bash
HOST="${1:-127.0.0.1}"
fail=0
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "http://$HOST:8099/" || echo 000)
[ "$code" = "200" ] && echo "PASS dashboard :8099 -> 200" || { echo "FAIL dashboard :8099 -> $code"; fail=1; }
if curl -s --max-time 5 "http://$HOST:11434/health" >/dev/null; then echo "PASS seat george-14 :11434 health"; else echo "FAIL seat george-14 :11434 health"; fail=1; fi
for u in george-14-cpp dashboard-serve hermes-gateway-sbx dweller; do
  if systemctl --user is-active --quiet "$u.service" 2>/dev/null || systemctl --user is-active --quiet "$u" 2>/dev/null; then
    echo "PASS unit $u active"
  else echo "FAIL unit $u not active"; fail=1; fi
done
[ "$fail" = 0 ] && echo "RECEIPT OK task-health host=$HOST verdict=HEALTHY" || { echo "RECEIPT FAIL task-health host=$HOST verdict=DEGRADED"; exit 1; }
