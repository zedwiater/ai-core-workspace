{
  description = "aicore knowledge: explainer-parity (explainer for composition:pc)";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
      pkg = pkgs.runCommand "aicore-knowledge-explainer-parity" {} ''
        mkdir -p $out/share/aicore-knowledge/explainer-parity $out/bin
        cp ${./content.md} $out/share/aicore-knowledge/explainer-parity/content.md
        cp ${./manifest.json} $out/share/aicore-knowledge/explainer-parity/manifest.json
        printf '#!/bin/sh\nexec cat ${./content.md}\n' > $out/bin/explainer-parity
        chmod +x $out/bin/explainer-parity
      '';
    in {
      lib.manifest = manifest;
      nixosModules.default = import ./module.nix;
      packages.${system} = { default = pkg; block = pkg; };
      apps.${system}.default = { type = "app"; program = "${pkg}/bin/explainer-parity"; };
      checks.${system}.manifest-shape = pkgs.runCommand "check-manifest-explainer-parity" {} ''
        ${pkgs.python3}/bin/python3 -c "
        import json
        m=json.load(open('${./manifest.json}'))
        assert m['category']=='knowledge' and 'describes' in m
        print('manifest ok')" | tee $out
      '';
    };
}
