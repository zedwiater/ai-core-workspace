{
  description = "aicore block: mic — The ears: the Brio microphone and the mic-watch loop that never stops listening for the house.";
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
        block = pkgs.runCommand "aicore-block-mic" {} ''
          mkdir -p $out/share/aicore-blocks/mic
          cp ${./manifest.json} $out/share/aicore-blocks/mic/manifest.json
          cp ${./module.nix} $out/share/aicore-blocks/mic/module.nix
        '';
      };
      checks.${system} = {
        manifest-shape = pkgs.runCommand "check-manifest-mic" {} ''
          ${pkgs.python3}/bin/python3 -c "
          import json,sys
          m=json.load(open('${./manifest.json}'))
          for k in ['name','kind','provenance','purpose','needs','offers','connectors']:
              assert k in m, 'missing '+k
          assert m['kind'] in ('drives-it','declares-and-verifies')
          assert m['name']=='mic'
          print('manifest ok')
          " | tee $out
        '';
        module-composes =
          let
            sys = nixpkgs.lib.nixosSystem {
              inherit system;
              modules = [
                self.nixosModules.default
                { nixpkgs.hostPlatform = "x86_64-linux"; }
                # minimal host stub so the bare system is bootable-shaped
                { fileSystems."/" = { device = "/dev/vda"; fsType = "ext4"; };
                   boot.loader.systemd-boot.enable = true; }
              ];
            };
          in pkgs.writeText "module-composes-mic" sys.config.system.build.toplevel.drvPath;
      };
    };
}
