{ lib, pkgs, ... }:
{
  options.aicore.blocks.game-stream = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  environment.systemPackages = [ pkgs.sunshine pkgs.moonlight-qt ];
  };
}
