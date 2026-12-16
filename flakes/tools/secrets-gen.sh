#!/bin/sh
# Generate secrets/pc.yaml: REPLACE-ME values encrypted to a THROWAWAY age
# key whose private half is shredded immediately. Run under `nix shell` with
# age + sops available. The real values are written by Zak at install time,
# encrypted to the machine's own key (secrets/README.md).
set -e
cd /src
KEY=$(mktemp)
rm -f "$KEY" # age-keygen refuses to overwrite an existing file
age-keygen -o "$KEY" 2>/dev/null
PUB=$(grep 'public key:' "$KEY" | cut -d' ' -f4)
printf 'openrouter-api-key: REPLACE-ME\ntailscale-auth-key: REPLACE-ME\nfrigate-env: REPLACE-ME\nimmich-env: REPLACE-ME\nha-secrets: REPLACE-ME\n' > /tmp/pc.plain.yaml
SOPS_AGE_KEY_FILE="$KEY" sops --encrypt --age "$PUB" /tmp/pc.plain.yaml > secrets/pc.yaml
rm -f /tmp/pc.plain.yaml
shred -u "$KEY" 2>/dev/null || rm -f "$KEY"
touch secrets/.generated
echo "pc.yaml generated (throwaway key shredded; all values REPLACE-ME)"
