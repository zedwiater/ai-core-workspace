{ lib, pkgs, ... }:
{
  options.aicore.blocks.sense-inputs = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.sense-inputs.present = true;
  };
}
