{ lib, pkgs, ... }:
let
  doc = pkgs.runCommand "aicore-knowledge-explainer-parity" {} ''
    mkdir -p $out/share/aicore-knowledge/explainer-parity
    cp ${./content.md} $out/share/aicore-knowledge/explainer-parity/content.md
    cp ${./manifest.json} $out/share/aicore-knowledge/explainer-parity/manifest.json
  '';
in {
  options.aicore.blocks.explainer-parity.present = lib.mkOption { type = lib.types.bool; default = true; };
  config.environment.systemPackages = [ doc ];
}
