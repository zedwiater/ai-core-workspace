{ config, pkgs, lib, ... }:
{
  imports = [ ./pc.nix ];

  # NAMED NODE VARIANT — pc-sdb (Zak's ruling, 2026-12-16): the PC
  # composition with the extra SSD (sdb, TeamGroup 512G) as the SYSTEM disk,
  # dual-booting beside the untouched Omarchy install on the NVMe, which
  # stays the default boot until this system earns the machine by testing.
  # Same flakes, named adjustments only (standard-set doctrine): everything
  # is inherited from hosts/pc.nix — hostname, kernel params, GPU — except
  # the disk layout below.
  #
  # sdb layout (GPT; full plan: ~/flake-deliverables/INSTALL-SDB-DUALBOOT-PLAN.md):
  #   sdb1  ESP    1G     vfat   label AICOREBOOT    -> /boot
  #         (this system's own systemd-boot. Distinct label on purpose:
  #         the label census of 2026-12-16 shows no BOOT/nixos label anywhere
  #         on the NVMe, and a second "BOOT" would make by-label mounts
  #         ambiguous across the two boots.)
  #   sdb2  root   160G   btrfs  label nixos, subvol @ -> /
  #   sdb3  data   rest   ext4   label CommunityData -> /mnt/community-storage
  #         (the kept community-storage files — models/, archrev42.tgz, the
  #         remaining VM artifacts — are restored here by the install plan's
  #         move-aside, so the path the rest of the system expects persists.)
  #
  # fileSystems is replaced wholesale (mkForce): pc.nix mounts
  # /mnt/community-storage from /dev/sdb1, which in THIS layout is the ESP —
  # that line must not survive the merge.
  fileSystems = lib.mkForce {
    "/" = { device = "/dev/disk/by-label/nixos"; fsType = "btrfs";
            options = [ "subvol=@" "compress=zstd" ]; };
    "/boot" = { device = "/dev/disk/by-label/AICOREBOOT"; fsType = "vfat"; };
    "/mnt/storage" = { device = "/dev/sda1"; fsType = "ext4"; options = [ "nofail" ]; };
    "/mnt/community-storage" = { device = "/dev/disk/by-label/CommunityData";
            fsType = "ext4"; options = [ "nofail" ]; };
  };

  # Router integration (Zak's ruling, 2026-12-16 12:43 ET: "when I say os
  # is right that includes router"): the always-seated router is part of
  # this install, enabled with its declared CPU plan — the same switch-on
  # pattern the router-lab composition graded 8/8 on 2026-12-15. The atom
  # entered every composition when the registry was rendered; only this
  # variant turns it on.
  aicore.blocks.router.enable = true;
  aicore.blocks.router.cpuPlan.enable = true;
}
