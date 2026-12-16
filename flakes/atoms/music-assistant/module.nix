{ lib, pkgs, ... }:
{
  options.aicore.blocks.music-assistant = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.music-assistant.stack = "oci-captured";
  };
}
