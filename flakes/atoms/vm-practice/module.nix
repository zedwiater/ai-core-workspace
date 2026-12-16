{ lib, pkgs, ... }:
{
  options.aicore.blocks.vm-practice = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.vm-practice.present = true;
  };
}
