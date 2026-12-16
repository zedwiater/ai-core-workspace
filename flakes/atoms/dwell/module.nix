{ lib, pkgs, ... }:
{
  options.aicore.blocks.dwell = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.dwell.present = true;
  };
}
