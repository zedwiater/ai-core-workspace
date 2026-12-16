{
  description = "aicore task: task-restart-seat";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
      pkg = pkgs.runCommand "task-restart-seat" {} ''
        mkdir -p $out/bin $out/share/aicore-blocks/task-restart-seat
        install -m755 ${./task.sh} $out/bin/task-restart-seat
        cp ${./manifest.json} $out/share/aicore-blocks/task-restart-seat/manifest.json
      '';
    in {
      lib.manifest = manifest;
      nixosModules.default = import ./module.nix;
      packages.${system} = { default = pkg; block = pkg; };
      apps.${system}.default = { type = "app"; program = "${pkg}/bin/task-restart-seat"; };
      checks.${system}.manifest-shape = pkgs.runCommand "check-manifest-task-restart-seat" {} ''
        ${pkgs.python3}/bin/python3 -c "
        import json
        m=json.load(open('${./manifest.json}'))
        assert m['category']=='tasks' and m['kind']=='task'
        print('manifest ok')" | tee $out
      '';
    };
}
