{ lib, pkgs, ... }:
{
  options.aicore.blocks.mcp-rings = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  aicore.blocks.mcp-rings.present = true;
  };
}
