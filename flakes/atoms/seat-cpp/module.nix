{ lib, pkgs, ... }:
{
  options.aicore.blocks.seat-cpp = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.seat-cpp.present = true;
  };
}
