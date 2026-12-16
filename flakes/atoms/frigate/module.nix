{ lib, pkgs, ... }:
{
  options.aicore.blocks.frigate = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.frigate.stack = "oci-captured";
  };
}
