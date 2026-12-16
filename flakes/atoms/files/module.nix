{ lib, pkgs, ... }:
{
  options.aicore.blocks.files = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.files.present = true;
  };
}
