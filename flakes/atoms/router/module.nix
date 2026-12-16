{ config, lib, pkgs, ... }:
let
  cfg = config.aicore.blocks.router;
  routerPkg = pkgs.runCommand "aicore-routerd" { } ''
    mkdir -p $out/libexec/aicore-router $out/share/aicore-blocks/router
    cp ${./routerd.py} $out/libexec/aicore-router/routerd.py
    cp ${./tiers.json} $out/libexec/aicore-router/tiers.json
    cp ${./manifest.json} $out/share/aicore-blocks/router/manifest.json
    cp ${./module.nix} $out/share/aicore-blocks/router/module.nix
  '';
  # The CPU structure (structure record §15: restructure the models and
  # their cpu structure so they never interrupt one another). Declared,
  # not hand-applied: the router + resident sensory set are pinned to the
  # low cores, the rotating pool gets the mid slice, the big seat gets
  # the bulk. 32-thread shape (PC capture); the plan is data — a smaller
  # machine re-cuts it in its own composition.
  cpuPlanUnits = {
    mic-watch = { CPUAffinity = "0-3"; };
    roam = { CPUAffinity = "0-3"; };
    george-chat = { CPUAffinity = "0-3"; };
    llama-router = { CPUAffinity = "4-11"; };
    llama-gemma = { CPUAffinity = "4-11"; };
    llama-qwen3b = { CPUAffinity = "4-11"; };
    george-14-cpp = { CPUAffinity = "12-31"; };
  };
in {
  options.aicore.blocks.router = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    enable = lib.mkOption {
      type = lib.types.bool; default = false;
      description = "Run the router. Off by default: registering this atom changes no system until a composition enables it.";
    };
    port = lib.mkOption { type = lib.types.int; default = 8077; };
    cpuPlan.enable = lib.mkOption {
      type = lib.types.bool; default = false;
      description = "Apply the declared CPU affinities to the seat units (only in compositions that opt in — the seats must exist there).";
    };
  };
  config = lib.mkMerge [
    { aicore.blocks.router.present = true; }
    (lib.mkIf cfg.enable {
      systemd.user.services.aicore-router = {
        description = "AI Core router — arbiter + parallel executor lane (§15)";
        wantedBy = [ "default.target" ];
        serviceConfig = {
          ExecStart = "${pkgs.python3}/bin/python3 ${routerPkg}/libexec/aicore-router/routerd.py --tiers ${routerPkg}/libexec/aicore-router/tiers.json --backend systemd --port ${toString cfg.port} --events %h/.local/state/aicore-router/events.jsonl --state-dir %h/.local/state/aicore-router --corpus /etc/aicore/flakes/FLAKE-REGISTRY.md";
          Restart = "on-failure";
          CPUAffinity = "0";
        };
      };
    })
    (lib.mkIf cfg.cpuPlan.enable {
      systemd.user.services = lib.mapAttrs
        (_: v: { serviceConfig = v; }) cpuPlanUnits;
    })
  ];
}
