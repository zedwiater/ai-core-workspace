#!/usr/bin/env bash
set -euo pipefail
LAYOUT="${1:?usage: task-layout <standard|deep-work|party|editing> [--test]}"
ACTION=switch
[ "${2:-}" = "--test" ] && ACTION=test
FLAKE="${AICORE_FLAKE:-/etc/aicore/flakes}"
case "$(hostname)" in
  dezritawre-oma) HOST=pc ;;
  aicore-vm) HOST=vm ;;
  *) HOST=pc ;;
esac
TARGET="$HOST"
[ "$LAYOUT" != "standard" ] && TARGET="$HOST-$LAYOUT"
CUR=$(tr -d ' \n' < /etc/aicore/layout 2>/dev/null || echo standard)
echo "layout switch: $CUR -> $LAYOUT (configuration: $TARGET, flake: $FLAKE, action: $ACTION)"
sudo nixos-rebuild "$ACTION" --flake "$FLAKE#$TARGET"
NEW=$(tr -d ' \n' < /etc/aicore/layout 2>/dev/null || echo standard)
if [ "$NEW" = "$LAYOUT" ]; then
  echo "RECEIPT OK task-layout from=$CUR to=$NEW host=$HOST action=$ACTION"
else
  echo "RECEIPT FAIL task-layout expected=$LAYOUT got=$NEW"; exit 1
fi
