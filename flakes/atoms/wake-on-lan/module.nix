{ lib, pkgs, ... }:
{
  options.aicore.blocks.wake-on-lan = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  environment.systemPackages = [ pkgs.wol pkgs.ethtool ];
  };
}
