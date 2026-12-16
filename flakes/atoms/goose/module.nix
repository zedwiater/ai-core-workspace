{ lib, pkgs, ... }:
{
  options.aicore.blocks.goose = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  environment.systemPackages = [ pkgs.goose-cli ];
  };
}
