#!/usr/bin/env bash
if command -v pacman >/dev/null; then
  n=$(pacman -Qu 2>/dev/null | wc -l); echo "pacman updates pending: $n"
  pacman -Qu 2>/dev/null | head -20 || true
elif [ -f /etc/NIXOS ]; then
  echo "NixOS host: updates arrive by flake lock update + rebuild inside the D-3 window"
  [ -f ~/ai-core-flakes/flake.lock ] && stat -c 'flake.lock mtime: %y' ~/ai-core-flakes/flake.lock || true
else
  echo "RECEIPT FAIL: unknown base"; exit 1
fi
echo "RECEIPT OK task-update-check"
