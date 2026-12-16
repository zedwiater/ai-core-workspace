{ config, pkgs, lib, ... }:
{
  networking.hostName = "aicore-vm";
  fileSystems."/" = { device = "/dev/disk/by-label/nixos"; fsType = "ext4"; };
  swapDevices = [ ];

  # Rig shape: the laptop profile the production-safety rule grades against.
  virtualisation.vmVariant = {
    virtualisation = {
      memorySize = 8192;
      cores = 4;
      diskSize = 40960;
      graphics = false;
      forwardPorts = [
        { from = "host"; host.port = 2222; guest.port = 22; }
        { from = "host"; host.port = 18099; guest.port = 8099; }
      ];
    };
  };

  # Rig-only console fallback (this host config never ships anywhere else).
  users.users.root.initialPassword = "rig";
  # Rig-only: passwordless wheel sudo so the layout switch can be graded
  # over SSH. Never in the pc host config.
  security.sudo.wheelNeedsPassword = false;

  # Experiments attach HERE (composition-level): a host entry in the
  # experiments list of the rig composition — added by editing the list,
  # removed by deleting the entry; the base (nixosConfigurations.pc) never
  # sees them. The cycle is graded by tools/experiment-cycle.sh.

  # Rig-only: the grading agent's key (the fleet keys in pc-keys.nix are
  # Zak's; the PC's tailnet door authenticates via Tailscale SSH, which is
  # why this key reaches the PC without being in authorized_keys).
  users.users.dezritawre.openssh.authorizedKeys.keys = [ "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIO/yKCseXFlntCAQIbD3Fk259oK2/YydbbmSstAxa+Hn hatch" "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIIi42YZ+ivNp2m8XM3FoCcUN6gxp4hii3gigga/EjwDl aicore-vm-staging" ];
}
