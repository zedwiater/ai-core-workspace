{
  description = "aicore block: vm-practice — VM practice: sandboxes and guest VMs — where the system experiments without touching itself.";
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
        block = pkgs.runCommand "aicore-block-vm-practice" {} ''
          mkdir -p $out/share/aicore-blocks/vm-practice
          cp ${./manifest.json} $out/share/aicore-blocks/vm-practice/manifest.json
          cp ${./module.nix} $out/share/aicore-blocks/vm-practice/module.nix
        '';
      };
      checks.${system} = {
        manifest-shape = pkgs.runCommand "check-manifest-vm-practice" {} ''
          ${pkgs.python3}/bin/python3 -c "
          import json,sys
          m=json.load(open('${./manifest.json}'))
          for k in ['name','kind','provenance','purpose','needs','offers','connectors']:
              assert k in m, 'missing '+k
          assert m['kind'] in ('drives-it','declares-and-verifies')
          assert m['name']=='vm-practice'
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
          in pkgs.writeText "module-composes-vm-practice" sys.config.system.build.toplevel.drvPath;
      };
    };
}
