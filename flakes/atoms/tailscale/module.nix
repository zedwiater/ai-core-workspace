{ lib, pkgs, ... }:
{
  options.aicore.blocks.tailscale = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  services.tailscale.enable = true;
  services.tailscale.useRoutingFeatures = "none";
  # Auth key: sops-provisioned at first boot (see composition secrets module).
  };
}
