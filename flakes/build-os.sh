#!/usr/bin/env bash
# Build the flake OS on the PC (the compile host). Production protection:
# check who/load first (task-headroom discipline); build niced, capped jobs;
# wave-sunday is LIVE PRODUCTION and is never touched by this script.
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.nix-profile/bin:$PATH"

echo "== step 0: headroom probe =="
who || true
uptime
free -g | head -2

echo "== step 0b: secrets placeholder (throwaway age key, REPLACE-ME values) =="
if [ ! -f secrets/.generated ]; then
  nix shell nixpkgs#age nixpkgs#sops --command bash -c '
    set -e
    KEY=$(mktemp)
    age-keygen -o "$KEY" 2>/dev/null
    PUB=$(grep "public key:" "$KEY" | awk "{print \$NF}")
    cat > secrets/pc.yaml.plain <<EOF
openrouter-api-key: REPLACE-ME
tailscale-auth-key: REPLACE-ME
frigate-env: REPLACE-ME
immich-env: REPLACE-ME
ha-secrets: REPLACE-ME
EOF
    SOPS_AGE_KEY_FILE="$KEY" sops --encrypt --age "$PUB" secrets/pc.yaml.plain > secrets/pc.yaml
    rm secrets/pc.yaml.plain
    shred -u "$KEY" || rm -f "$KEY"
    touch secrets/.generated
    echo "pc.yaml generated (throwaway key shredded; values are REPLACE-ME)"
  '
fi

echo "== step 1: lock =="
nix flake lock

echo "== step 2: registry consistency =="
nix build .#registry-check --no-link --print-out-paths

echo "== step 3: composition evaluates =="
nix build .#checks.x86_64-linux.pc-evaluates .#checks.x86_64-linux.vm-evaluates --no-link --print-out-paths

echo "== step 4: build the system (niced, capped) =="
nice -n 10 nix build .#nixosConfigurations.pc.config.system.build.toplevel \
  --max-jobs 4 --cores 4 --out-link result-pc

echo "== step 5: build the ISO =="
nice -n 10 nix build .#iso --max-jobs 4 --cores 4 --out-link result-iso
ISO=$(readlink -f result-iso)/iso/*.iso
ls -la "$ISO"
sha256sum "$ISO"
echo "BUILD OK"
