{
  description = "router-lab — the router switched ON: the standard composition + the router atom (enabled, CPU-planned) on the vm host shape. An experiment composition in the tree's own pattern (cf. tools/experiment-cycle.sh): it consumes the root flake's exported lib and adds ONLY the router pieces. Building or evaluating it touches no standard composition; removing the directory removes the experiment. CAVEAT (receipted 2026-12-15): the relative path inputs below resolve when this tree is consumed as a git checkout or a real directory tree; when the tree is consumed as a copied leaf flake (the aicore-build container's /src), nix copies this directory alone into the store and '../..' climbs out of the copy — pure evaluation then refuses it. Tonight's grade therefore used an equivalent wrapper with absolute path inputs (identical module list and options; only the input URL spelling differs) — see grading/ROUTER-BUILD-20261215.md.";

  inputs = {
    aicore.url = "path:../..";
    router.url = "path:../../atoms/router";
    task-router.url = "path:../../atoms/task-router";
  };

  outputs = { aicore, router, task-router, ... }: {
    nixosConfigurations.router-lab = aicore.inputs.nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = aicore.lib.compositionModules ++ [
        aicore.lib.hostModules.vm
        router.nixosModules.default
        task-router.nixosModules.default
        {
          aicore.blocks.router.enable = true;
          aicore.blocks.router.cpuPlan.enable = true;
        }
      ];
    };
  };
}
