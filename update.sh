#!/usr/bin/env bash
# The patcher: fetch the latest tree and re-run the installer.
# Re-running IS the designed patch path — the installer backs up
# the previous install, merges with the running system (your
# seat, your tuned services), redeploys, and re-validates, door
# included. No uninstall needed to take a fix.
# For a full reset instead: bash install.sh uninstall, then
# bash install.sh.
#
# Order is the safety (2026-12-02): refuse to pull over a dirty
# tree first — a pull that half-lands leaves the installer
# deploying a tree nobody chose — then pull, then install. The
# installer asks for sudo once, up front, in its own voice; this
# script never elevates itself.
set -e
cd "$(dirname "$0")"
if [ -n "$(git status --porcelain)" ]; then
    echo "🛑 This tree has local changes — the patcher will not pull over them."
    echo "   Commit or stash them first, then re-run. Nothing was touched."
    exit 1
fi
echo "🔄 Pulling the latest tree..."
git pull -q
echo "🔧 Re-running the installer (merge + backup + redeploy)..."
echo "   It will ask for sudo once, up front — that prompt is the installer's own."
bash install.sh
