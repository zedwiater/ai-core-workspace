{ lib, pkgs, ... }:
{
  options.aicore.blocks.backup-update = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.backup-update.present = true;
  };
}
