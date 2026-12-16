{
  description = "aicore knowledge: sop-limine-cmdline (sop for task-limine-cmdline)";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
      pkg = pkgs.runCommand "aicore-knowledge-sop-limine-cmdline" {} ''
        mkdir -p $out/share/aicore-knowledge/sop-limine-cmdline $out/bin
        cp ${./content.md} $out/share/aicore-knowledge/sop-limine-cmdline/content.md
        cp ${./manifest.json} $out/share/aicore-knowledge/sop-limine-cmdline/manifest.json
        printf '#!/bin/sh\nexec cat ${./content.md}\n' > $out/bin/sop-limine-cmdline
        chmod +x $out/bin/sop-limine-cmdline
      '';
    in {
      lib.manifest = manifest;
      nixosModules.default = import ./module.nix;
      packages.${system} = { default = pkg; block = pkg; };
      apps.${system}.default = { type = "app"; program = "${pkg}/bin/sop-limine-cmdline"; };
      checks.${system}.manifest-shape = pkgs.runCommand "check-manifest-sop-limine-cmdline" {} ''
        ${pkgs.python3}/bin/python3 -c "
        import json
        m=json.load(open('${./manifest.json}'))
        assert m['category']=='knowledge' and 'describes' in m
        print('manifest ok')" | tee $out
      '';
    };
}
