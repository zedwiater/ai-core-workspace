{ lib, pkgs, ... }:
{
  options.aicore.blocks.failover = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.failover.present = true;
  };
}
