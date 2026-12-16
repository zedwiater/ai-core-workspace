{ lib, pkgs, ... }:
{
  options.aicore.blocks.bitwarden = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  # Desktop client NOT carried: bitwarden-desktop rides electron-39.8.10, which
  # nixpkgs refuses as insecure (graded 2026-12-14). The CLI is the carried leg;
  # the desktop app is Zak's call (permit insecure Electron, or web vault).
  environment.systemPackages = [ pkgs.bitwarden-cli ];
  # services.vaultwarden.enable stays false until the composition seats it (not a tonight-function).
  };
}
