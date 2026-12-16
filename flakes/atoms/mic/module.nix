{ lib, pkgs, ... }:
{
  options.aicore.blocks.mic = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.mic.present = true;
  };
}
