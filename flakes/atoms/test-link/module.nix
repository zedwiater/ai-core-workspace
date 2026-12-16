{ lib, pkgs, ... }:
{
  options.aicore.blocks.test-link = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.test-link.present = true;
  };
}
