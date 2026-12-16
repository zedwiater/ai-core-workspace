{ lib, pkgs, ... }:
{
  options.aicore.blocks.sound = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  services.pipewire = { enable = true; alsa.enable = true; pulse.enable = true; };
  services.pipewire.wireplumber.enable = true;
  };
}
