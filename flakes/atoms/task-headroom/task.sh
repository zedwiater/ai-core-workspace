#!/usr/bin/env bash
echo "# headroom probe: $(hostname) $(date -Is)"
who || true
uptime
free -g | head -2
for u in dweller george-14-cpp dashboard-serve; do
  systemctl --user is-active "$u" >/dev/null 2>&1 && echo "production unit $u: active" || echo "production unit $u: NOT ACTIVE (note)"
done
echo "RECEIPT OK task-headroom (GO only if no interactive user above and load is the stack's own)"
