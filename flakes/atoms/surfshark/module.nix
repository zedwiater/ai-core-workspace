{ lib, pkgs, ... }:
{
  options.aicore.blocks.surfshark = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.surfshark.present = true;
  };
}
