#!/bin/sh
# Re-grade the two early FAILs with a warm store and a 1h timeout:
# backup-update (first-run 1200s timeout on a cold store — rig artifact) and
# bitwarden (Electron refusal — atom fixed to the CLI leg since).
export NIX_CONFIG="experimental-features = nix-command flakes
sandbox = false"
cd /src || exit 1
for n in backup-update bitwarden; do
  if timeout 3600 nix flake check "./atoms/$n" > "grading/$n.retry.log" 2>&1; then
    echo "$n PASS" >> grading/retry.tsv
  else
    echo "$n FAIL" >> grading/retry.tsv
  fi
done
echo DONE >> grading/retry.tsv
