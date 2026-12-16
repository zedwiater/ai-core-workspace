{ lib, pkgs, ... }:
{
  options.aicore.blocks.george-loops = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.george-loops.present = true;
  };
}
