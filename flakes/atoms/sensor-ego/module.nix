{ lib, pkgs, ... }:
{
  options.aicore.blocks.sensor-ego = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.sensor-ego.present = true;
  };
}
