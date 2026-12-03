#!/usr/bin/env bash
# install-cli.sh — AI Core CLI distro segment installer (headless).
# Installs the baked-in Layer-2 pieces (greeter/census, survey,
# script floor, lexical semantic index over the guidance corpus,
# headless dashboard serve) into a clean prefix. No desktop, no GTK,
# no MCP rings, no seat weights: least bloat governs (addendum S2.6).
# Usage: install-cli.sh [--prefix DIR] [--no-systemd]
#   default prefix /opt/ai-core-cli. Run as root for systemd units.
set -euo pipefail
PREFIX="/opt/ai-core-cli"; SYSTEMD=1
while [ $# -gt 0 ]; do
  case "$1" in
    --prefix) PREFIX="$2"; shift 2;;
    --no-systemd) SYSTEMD=0; shift;;
    *) echo "unknown arg: $1" >&2; exit 2;;
  esac
done
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"   # repo root from release/cli/
CLI_SRC="$ROOT/release/cli"
echo "AI Core CLI installer — prefix $PREFIX (source $ROOT)"
mkdir -p "$PREFIX/core" "$PREFIX/cli" "$PREFIX/state"
cp "$ROOT/source/core/census.py" "$ROOT/source/core/survey.py" \
   "$ROOT/source/core/websearch.py" "$ROOT/source/core/pipes.py" "$PREFIX/core/"
cp -r "$ROOT/source/guidance-corpus" "$PREFIX/corpus"
cp "$CLI_SRC/cli_index.py" "$CLI_SRC/floor_runner.py" "$CLI_SRC/greeter.py" \
   "$CLI_SRC/dashboard_headless.py" "$PREFIX/cli/"
chmod +x "$PREFIX/cli/"*.py "$PREFIX/core/"*.py
ln -sf "$PREFIX/cli/floor_runner.py" "$PREFIX/ai-core-floor"
ln -sf "$PREFIX/cli/greeter.py" "$PREFIX/ai-core-greeter"
if [ "$SYSTEMD" = 1 ] && [ -d /etc/systemd/system ] && [ "$(id -u)" = 0 ]; then
  for u in ai-core-cli-greeter ai-core-cli-dashboard; do
    sed "s|@PREFIX@|$PREFIX|g" "$CLI_SRC/$u.service" > "/etc/systemd/system/$u.service"
  done
  systemctl daemon-reload
  systemctl enable ai-core-cli-greeter.service ai-core-cli-dashboard.service >/dev/null 2>&1 || true
  echo "systemd units installed: ai-core-cli-greeter.service ai-core-cli-dashboard.service"
else
  echo "systemd skipped (--no-systemd, non-root, or no systemd dir)"
fi
echo "installed files:"
find "$PREFIX" -type f | sort
echo "AI Core CLI install complete."
