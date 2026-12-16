{ lib, pkgs, ... }:
{
  options.aicore.blocks.home-link = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.home-link.present = true;
  };
}
