{ lib, pkgs, ... }:
{
  options.aicore.blocks.delta-loop = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.delta-loop.present = true;
  };
}
