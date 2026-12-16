{
  description = "aicore task: task-headroom";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41";
  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
      pkg = pkgs.runCommand "task-headroom" {} ''
        mkdir -p $out/bin $out/share/aicore-blocks/task-headroom
        install -m755 ${./task.sh} $out/bin/task-headroom
        cp ${./manifest.json} $out/share/aicore-blocks/task-headroom/manifest.json
      '';
    in {
      lib.manifest = manifest;
      nixosModules.default = import ./module.nix;
      packages.${system} = { default = pkg; block = pkg; };
      apps.${system}.default = { type = "app"; program = "${pkg}/bin/task-headroom"; };
      checks.${system}.manifest-shape = pkgs.runCommand "check-manifest-task-headroom" {} ''
        ${pkgs.python3}/bin/python3 -c "
        import json
        m=json.load(open('${./manifest.json}'))
        assert m['category']=='tasks' and m['kind']=='task'
        print('manifest ok')" | tee $out
      '';
    };
}
