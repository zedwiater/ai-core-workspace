{ lib, pkgs, ... }:
{
  options.aicore.blocks.steam = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  programs.steam.enable = true;
  };
}
