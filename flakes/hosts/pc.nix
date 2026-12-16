{ config, pkgs, lib, ... }:
{
  networking.hostName = "dezritawre-oma";

  # Tonight's hand-set kernel parameter, carried declaratively on this host
  # (on the Omarchy host it lives in /etc/default/limine — see task-limine-cmdline).
  boot.kernelParams = [ "amdgpu.lockup_timeout=10000" ];
  boot.initrd.kernelModules = [ "amdgpu" ];

  # Disk layout for the install (labels set by the install path; the data
  # disks are mounted UNTOUCHED — their contents persist by placement).
  fileSystems = {
    "/" = { device = "/dev/disk/by-label/nixos"; fsType = "btrfs";
            options = [ "subvol=@" "compress=zstd" ]; };
    "/boot" = { device = "/dev/disk/by-label/BOOT"; fsType = "vfat"; };
    "/mnt/storage" = { device = "/dev/sda1"; fsType = "ext4"; options = [ "nofail" ]; };
    "/mnt/community-storage" = { device = "/dev/sdb1"; fsType = "ext4"; options = [ "nofail" ]; };
  };
  swapDevices = [ ];
}
