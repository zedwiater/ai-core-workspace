{ config, pkgs, lib, ... }:
{
  # The thin host floor (host-base atom's system side).
  boot.loader.systemd-boot.enable = true;
  boot.loader.efi.canTouchEfiVariables = true;
  # Default kernel pin of the base (NOT linuxPackages_latest: at the pinned
  # rev, latest breaks the ZFS module eval the installer image needs —
  # graded 2026-12-14; the default pin is the supportable choice).

  networking.networkmanager.enable = true;
  networking.firewall = {
    enable = true;
    # LAN services the house uses; the tailnet interface is trusted wholesale.
    allowedTCPPorts = [ 22 8123 8099 2283 8971 ];
    trustedInterfaces = [ "tailscale0" ];
  };

  users.users.dezritawre = {
    isNormalUser = true;
    uid = 1000;
    description = "dezritawre";
    extraGroups = [ "wheel" "docker" "networkmanager" "video" "audio" ];
    # Fleet public keys, captured live 2026-12-14 (public material).
    openssh.authorizedKeys.keys = import ../hosts/pc-keys.nix;
    # No password is baked in. The owner password is set at install time
    # (Zak's step, per the Arch credential ruling 2026-12-11).
    linger = true; # user services (the whole George fleet) run from boot
  };
  services.openssh.enable = true; # hardening settings come from the ssh atom

  # GPU: RX 6600 XT (Navi 23) primary + RX 550 — Mesa/RADV Vulkan for the seats.
  hardware.graphics.enable = true;
  hardware.enableRedistributableFirmware = true;

  zramSwap.enable = true; # tonight: 46G zram swap on the PC

  # The active layout's name (layout modules override this) and the registry
  # itself, shipped inside the system so task-layout can switch generations
  # from /etc/aicore/flakes without hunting for a checkout.
  # The /etc/aicore/layout marker is defined ONLY by the active layout
  # module (layouts/<name>.nix) — environment.etc text concatenates across
  # modules, so a second definition here corrupted the marker (graded
  # 2026-12-14).

  time.timeZone = "America/New_York";
  i18n.defaultLocale = "en_US.UTF-8";

  # Unfree by design: Steam and Brave are carried functions of this house
  # (steam + brave atoms). Named here, visible in the registry report.
  nixpkgs.config.allowUnfree = true;

  nix.settings = {
    experimental-features = [ "nix-command" "flakes" ];
    auto-optimise-store = true;
  };
  nix.gc = { automatic = true; dates = "weekly"; options = "--delete-older-than 30d"; };

  system.stateVersion = "25.11";
}
