{ lib, pkgs, ... }:
{
  options.aicore.blocks.screenshot = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  environment.systemPackages = [ pkgs.grim pkgs.slurp pkgs.swappy ];
  };
}
