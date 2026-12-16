{ lib, pkgs, ... }:
{
  options.aicore.blocks.print = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  services.printing.enable = true;
  };
}
