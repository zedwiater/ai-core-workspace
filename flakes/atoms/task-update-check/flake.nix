{
  description = "aicore task: task-update-check";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
      pkg = pkgs.runCommand "task-update-check" {} ''
        mkdir -p $out/bin $out/share/aicore-blocks/task-update-check
        install -m755 ${./task.sh} $out/bin/task-update-check
        cp ${./manifest.json} $out/share/aicore-blocks/task-update-check/manifest.json
      '';
    in {
      lib.manifest = manifest;
      nixosModules.default = import ./module.nix;
      packages.${system} = { default = pkg; block = pkg; };
      apps.${system}.default = { type = "app"; program = "${pkg}/bin/task-update-check"; };
      checks.${system}.manifest-shape = pkgs.runCommand "check-manifest-task-update-check" {} ''
        ${pkgs.python3}/bin/python3 -c "
        import json
        m=json.load(open('${./manifest.json}'))
        assert m['category']=='tasks' and m['kind']=='task'
        print('manifest ok')" | tee $out
      '';
    };
}
