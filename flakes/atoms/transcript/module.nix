{ lib, pkgs, ... }:
{
  options.aicore.blocks.transcript = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.transcript.present = true;
  };
}
