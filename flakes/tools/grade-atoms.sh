#!/bin/sh
export NIX_CONFIG="experimental-features = nix-command flakes
sandbox = false"
cd /src || exit 1
mkdir -p grading
: > grading/atoms.tsv
for d in atoms/*/; do
  n=$(basename "$d")
  if timeout 1200 nix flake check "./atoms/$n" > "grading/$n.check.log" 2>&1; then
    echo "$n PASS" >> grading/atoms.tsv
  else
    echo "$n FAIL" >> grading/atoms.tsv
  fi
done
echo DONE >> grading/atoms.tsv
