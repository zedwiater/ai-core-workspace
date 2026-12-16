{ lib, pkgs, ... }:
{
  options.aicore.blocks.storage = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.storage.present = true;
  };
}
