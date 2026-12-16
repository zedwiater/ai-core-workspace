{
  description = "aicore block: backup-update — Backup and updates: the nightly window, the announced reboot, the way back.";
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
        block = pkgs.runCommand "aicore-block-backup-update" {} ''
          mkdir -p $out/share/aicore-blocks/backup-update
          cp ${./manifest.json} $out/share/aicore-blocks/backup-update/manifest.json
          cp ${./module.nix} $out/share/aicore-blocks/backup-update/module.nix
        '';
      };
      checks.${system} = {
        manifest-shape = pkgs.runCommand "check-manifest-backup-update" {} ''
          ${pkgs.python3}/bin/python3 -c "
          import json,sys
          m=json.load(open('${./manifest.json}'))
          for k in ['name','kind','provenance','purpose','needs','offers','connectors']:
              assert k in m, 'missing '+k
          assert m['kind'] in ('drives-it','declares-and-verifies')
          assert m['name']=='backup-update'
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
          in pkgs.writeText "module-composes-backup-update" sys.config.system.build.toplevel.drvPath;
      };
    };
}
