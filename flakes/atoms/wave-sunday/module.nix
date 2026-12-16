{ lib, pkgs, ... }:
{
  options.aicore.blocks.wave-sunday = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.wave-sunday.present = true;
  };
}
