{ lib, pkgs, ... }:
{
  options.aicore.blocks.dns-path = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.dns-path.present = true;
  };
}
