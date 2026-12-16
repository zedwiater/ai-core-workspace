#!/usr/bin/env bash
set -euo pipefail
T="${1:?usage: task-inspect <path-or-unit>}"
if [ -f "$T" ]; then
  echo "# inspect: $T"
  echo "# size=$(stat -c%s "$T") mtime=$(stat -c%y "$T") sha256=$(sha256sum "$T" | cut -d' ' -f1)"
  cat "$T"
elif systemctl --user cat "$T" >/dev/null 2>&1; then
  echo "# inspect: user unit $T"
  systemctl --user cat "$T"
elif systemctl cat "$T" >/dev/null 2>&1; then
  echo "# inspect: system unit $T"
  systemctl cat "$T"
else
  echo "RECEIPT FAIL: $T is neither a file nor a unit"; exit 1
fi
echo "RECEIPT OK task-inspect target=$T"
