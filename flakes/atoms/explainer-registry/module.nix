{ lib, pkgs, ... }:
let
  doc = pkgs.runCommand "aicore-knowledge-explainer-registry" {} ''
    mkdir -p $out/share/aicore-knowledge/explainer-registry
    cp ${./content.md} $out/share/aicore-knowledge/explainer-registry/content.md
    cp ${./manifest.json} $out/share/aicore-knowledge/explainer-registry/manifest.json
  '';
in {
  options.aicore.blocks.explainer-registry.present = lib.mkOption { type = lib.types.bool; default = true; };
  config.environment.systemPackages = [ doc ];
}
