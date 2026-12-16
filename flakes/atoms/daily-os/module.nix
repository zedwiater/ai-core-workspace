{ lib, pkgs, ... }:
{
  options.aicore.blocks.daily-os = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.daily-os.present = true;
  };
}
