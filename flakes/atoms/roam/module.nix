{ lib, pkgs, ... }:
{
  options.aicore.blocks.roam = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.roam.present = true;
  };
}
