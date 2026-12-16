{ lib, pkgs, ... }:
let
  doc = pkgs.runCommand "aicore-knowledge-sop-install-os" {} ''
    mkdir -p $out/share/aicore-knowledge/sop-install-os
    cp ${./content.md} $out/share/aicore-knowledge/sop-install-os/content.md
    cp ${./manifest.json} $out/share/aicore-knowledge/sop-install-os/manifest.json
  '';
in {
  options.aicore.blocks.sop-install-os.present = lib.mkOption { type = lib.types.bool; default = true; };
  config.environment.systemPackages = [ doc ];
}
