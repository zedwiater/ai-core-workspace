{ lib, pkgs, ... }:
let
  doc = pkgs.runCommand "aicore-knowledge-sop-sudo-hands" {} ''
    mkdir -p $out/share/aicore-knowledge/sop-sudo-hands
    cp ${./content.md} $out/share/aicore-knowledge/sop-sudo-hands/content.md
    cp ${./manifest.json} $out/share/aicore-knowledge/sop-sudo-hands/manifest.json
  '';
in {
  options.aicore.blocks.sop-sudo-hands.present = lib.mkOption { type = lib.types.bool; default = true; };
  config.environment.systemPackages = [ doc ];
}
