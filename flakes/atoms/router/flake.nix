{
  description = "aicore block: router — The always-seated CPU/RAM router: arbiter of the tiers + the parallel web/quick-action lane (§15).";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
    in {
      lib.manifest = manifest;
      nixosModules.default = import ./module.nix;
      packages.${system} = {
        default = self.packages.${system}.block;
        block = pkgs.runCommand "aicore-block-router" {} ''
          mkdir -p $out/share/aicore-blocks/router $out/libexec/aicore-router
          cp ${./manifest.json} $out/share/aicore-blocks/router/manifest.json
          cp ${./module.nix} $out/share/aicore-blocks/router/module.nix
          cp ${./routerd.py} $out/libexec/aicore-router/routerd.py
          cp ${./tiers.json} $out/libexec/aicore-router/tiers.json
        '';
      };
      checks.${system} = {
        manifest-shape = pkgs.runCommand "check-manifest-router" {} ''
          ${pkgs.python3}/bin/python3 -c "
          import json,sys
          m=json.load(open('${./manifest.json}'))
          for k in ['name','kind','provenance','purpose','needs','offers','connectors']:
              assert k in m, 'missing '+k
          assert m['kind'] in ('drives-it','declares-and-verifies')
          assert m['name']=='router'
          print('manifest ok')
          " | tee $out
        '';
        core-compiles = pkgs.runCommand "check-router-core" {} ''
          ${pkgs.python3}/bin/python3 -m py_compile ${./routerd.py} ${./tests/mock_tier.py} ${./tests/grade_router.py}
          ${pkgs.python3}/bin/python3 -c "
          import json
          t=json.load(open('${./tiers.json}'))['tiers']
          classes={s['class'] for s in t.values()}
          assert {'resident','big','rotating','service','protected'} <= classes, classes
          assert any(s['class']=='protected' for s in t.values()), 'a protected tier must exist'
          print('tier table ok:', len(t), 'tiers')
          " | tee $out
        '';
        module-composes =
          let
            sys = nixpkgs.lib.nixosSystem {
              inherit system;
              modules = [
                self.nixosModules.default
                { nixpkgs.hostPlatform = "x86_64-linux"; }
                { fileSystems."/" = { device = "/dev/vda"; fsType = "ext4"; };
                  boot.loader.systemd-boot.enable = true; }
              ];
            };
          in pkgs.writeText "module-composes-router" sys.config.system.build.toplevel.drvPath;
      };
    };
}
