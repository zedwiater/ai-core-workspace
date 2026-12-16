{ lib, pkgs, ... }:
{
  options.aicore.blocks.home-assistant = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.home-assistant.stack = "oci-captured";
  };
}
