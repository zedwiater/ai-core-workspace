#!/bin/sh
# Composition build grading, inside the aicore-build container on the PC.
export NIX_CONFIG="experimental-features = nix-command flakes
sandbox = false"
NP="github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41"
cd /src || exit 1
exec >> grading/build.log 2>&1
echo "=== build started $(date -Is) ==="
if [ ! -f secrets/.generated ]; then
  nix shell "$NP#age" "$NP#sops" --command sh /src/tools/secrets-gen.sh || echo "SECRETS-GEN FAILED"
fi
nix flake lock 2>&1 | tail -2 || echo "LOCK FAILED"
echo "--- registry-check ---"
nix build .#registry-check --no-link --print-out-paths || echo "REGISTRY-CHECK FAILED"
echo "--- composition evaluates ---"
nix build .#checks.x86_64-linux.pc-evaluates .#checks.x86_64-linux.vm-evaluates --no-link --print-out-paths || echo "EVAL FAILED"
echo "--- toplevel ---"
nix build .#nixosConfigurations.pc.config.system.build.toplevel --out-link /src/result-pc || echo "TOPLEVEL FAILED"
echo "--- iso ---"
nix build .#iso --out-link /src/result-iso || echo "ISO FAILED"
echo "=== build finished $(date -Is) ==="
