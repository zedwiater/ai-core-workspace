{ lib, pkgs, ... }:
let
  doc = pkgs.runCommand "aicore-knowledge-sop-limine-cmdline" {} ''
    mkdir -p $out/share/aicore-knowledge/sop-limine-cmdline
    cp ${./content.md} $out/share/aicore-knowledge/sop-limine-cmdline/content.md
    cp ${./manifest.json} $out/share/aicore-knowledge/sop-limine-cmdline/manifest.json
  '';
in {
  options.aicore.blocks.sop-limine-cmdline.present = lib.mkOption { type = lib.types.bool; default = true; };
  config.environment.systemPackages = [ doc ];
}
