{ lib, pkgs, ... }:
{
  options.aicore.blocks.host-base = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.host-base.present = true;
  };
}
