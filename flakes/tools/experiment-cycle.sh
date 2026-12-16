#!/usr/bin/env bash
# Grade the experiment cycle (composition-level, registry doctrine):
#   1. hash the base VM composition (toplevel drvPath)
#   2. add an experiment flake to a wrapper composition -> marker present
#   3. remove it -> base drvPath identical (the base was never touched)
# Run on the build host, from the repo root.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.nix-profile/bin:$PATH"

base() { nix eval --raw .#nixosConfigurations.vm.config.system.build.toplevel.drvPath; }

H0=$(base)
echo "base vm toplevel: $H0"

WORK=$(mktemp -d)
mkdir -p "$WORK/exp"
cat > "$WORK/exp/flake.nix" <<'EOF'
{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41";
  outputs = { self, nixpkgs }: {
    nixosModules.default = { ... }: {
      environment.etc."experiment-marker".text = "experiment present\n";
      environment.systemPackages = [ ];
    };
  };
}
EOF
cat > "$WORK/flake.nix" <<EOF
{
  inputs.aicore.url = "path:$PWD";
  inputs.exp.url = "path:$WORK/exp";
  outputs = { aicore, exp, ... }: {
    nixosConfigurations.vm-exp = aicore.inputs.nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = aicore.lib.compositionModules
        ++ [ aicore.lib.hostModules.vm exp.nixosModules.default ];
    };
  };
}
EOF
cd "$WORK"
nix flake lock >/dev/null 2>&1
MARKER=$(nix eval --raw .#nixosConfigurations.vm-exp.config.environment.etc."experiment-marker".text)
echo "with experiment: marker = '$MARKER'"
H1=$(nix eval --raw .#nixosConfigurations.vm-exp.config.system.build.toplevel.drvPath)
echo "experiment vm toplevel: $H1 (differs from base, as it must)"
cd - >/dev/null
rm -rf "$WORK"
H2=$(base)
echo "after removal, base vm toplevel: $H2"
if [ "$H0" = "$H2" ] && [ "$MARKER" = "experiment present" ] && [ "$H0" != "$H1" ]; then
  echo "RECEIPT OK experiment-cycle: added -> present -> removed -> base unchanged ($H0)"
else
  echo "RECEIPT FAIL experiment-cycle"; exit 1
fi
