{ lib, pkgs, ... }:
let
  doc = pkgs.runCommand "aicore-knowledge-explainer-secrets" {} ''
    mkdir -p $out/share/aicore-knowledge/explainer-secrets
    cp ${./content.md} $out/share/aicore-knowledge/explainer-secrets/content.md
    cp ${./manifest.json} $out/share/aicore-knowledge/explainer-secrets/manifest.json
  '';
in {
  options.aicore.blocks.explainer-secrets.present = lib.mkOption { type = lib.types.bool; default = true; };
  config.environment.systemPackages = [ doc ];
}
