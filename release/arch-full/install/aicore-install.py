#!/usr/bin/env python3
"""aicore-install — unattended install of the AI Core Arch OS.

Drives archinstall's own API (the bookshelf tool — Omarchy's
installer lineage — not a re-implementation): partition the target,
pacstrap base + kernel, add the AI Core package set, create the
owner user, install GRUB, enable the base services; then copy the
AI Core layer + payloads from the live system into the target and
run the layer installer in the chroot, lay the desktop config, and
enable the aicore units. The installed system's first boot then
runs the same greeter + first-boot firing test as the live image
(install-time doctrine: the user starts on a proven OS).

Usage: aicore-install.py /dev/vdX --yes [--user-password PW]
                         [--hostname NAME]
Safety: --yes is required (this WIPES the named disk); the disk
must be a whole block device >= 12 GiB; /dev/sr* and loop devices
are refused. Encryption: NONE in this image — the unlock policy is
decided at image time (standing AIOS rule); this test image ships
unencrypted and says so, a production image can add LUKS here.
"""
import argparse, json, shutil, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "/usr/lib/python3.14/site-packages")

from archinstall.lib.disk.device_handler import device_handler
from archinstall.lib.disk.filesystem import FilesystemHandler
from archinstall.lib.installer import Installer
from archinstall.lib.models.bootloader import Bootloader
from archinstall.lib.models.device import (
    DeviceModification, DiskLayoutConfiguration, DiskLayoutType,
    FilesystemType, ModificationStatus, PartitionFlag,
    PartitionModification, PartitionType, Size, Unit)
from archinstall.lib.models.users import Password, User

AICORE_SHARE = Path("/usr/share/aicore")
TARGET = Path("/mnt/aicore-target")


def die(msg):
    print(f"INSTALL_FAIL {msg}")
    sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("device")
    ap.add_argument("--yes", action="store_true",
                    help="required: confirms the named disk is wiped")
    ap.add_argument("--user-password", default="aicore")
    ap.add_argument("--hostname", default="aicore")
    args = ap.parse_args()

    if not args.yes:
        die("refusing without --yes (this wipes the target disk)")
    dev = Path(args.device)
    if dev.name.startswith(("sr", "loop")) or not dev.exists():
        die(f"bad target device: {dev}")
    nbytes = int(subprocess.run(["blockdev", "--getsize64", str(dev)],
                                capture_output=True, text=True).stdout)
    if nbytes < 12 * 1024 ** 3:
        die("target disk too small (<12 GiB)")
    device = device_handler.get_device(dev)
    if not device:
        die(f"archinstall sees no device at {dev}")
    sector = device.device_info.sector_size

    pkgs_file = AICORE_SHARE / "install" / "packages.txt"
    pkgs = [ln.strip() for ln in pkgs_file.read_text().splitlines()
            if ln.strip() and not ln.strip().startswith("#")]
    print(f"INSTALL_START device={dev} packages={len(pkgs)} "
          f"ts={time.strftime('%Y-%m-%dT%H:%M:%S%z')}")

    # --- layout: 1 GiB fat32 /boot (esp+boot), rest ext4 /
    dm = DeviceModification(device, wipe=True)
    boot = PartitionModification(
        status=ModificationStatus.CREATE, type=PartitionType.PRIMARY,
        start=Size(1, Unit.MiB, sector),
        length=Size(1024, Unit.MiB, sector),
        mountpoint=Path("/boot"), fs_type=FilesystemType.FAT32,
        flags=[PartitionFlag.BOOT, PartitionFlag.ESP])
    dm.add_partition(boot)
    root_start = Size(1025, Unit.MiB, sector)
    root = PartitionModification(
        status=ModificationStatus.CREATE, type=PartitionType.PRIMARY,
        start=root_start,
        length=device.device_info.total_size - root_start
               - Size(2, Unit.MiB, sector),
        mountpoint=Path("/"), fs_type=FilesystemType.EXT4,
        mount_options=[])
    dm.add_partition(root)
    disk_config = DiskLayoutConfiguration(
        config_type=DiskLayoutType.Default, device_modifications=[dm])

    fs = FilesystemHandler(disk_config)
    fs.perform_filesystem_operations()

    TARGET.mkdir(parents=True, exist_ok=True)
    with Installer(TARGET, disk_config, kernels=["linux"]) as inst:
        inst.mount_ordered_layout()
        inst.minimal_installation(hostname=args.hostname)
        inst.add_bootloader(Bootloader.Grub)
        inst.add_additional_packages(pkgs)
        user = User("aicore", Password(plaintext=args.user_password),
                    True, groups=["wheel", "audio", "video", "input",
                                  "storage", "network"])
        inst.create_users(user)
        try:
            inst.set_timezone("UTC")
        except Exception as e:
            print(f"tz: {e}")
        inst.enable_service(["NetworkManager", "sshd", "greetd",
                             "tailscaled", "bluetooth", "avahi-daemon",
                             "podman.socket"])

        # --- AI Core payload + layer into the target
        dst_share = TARGET / "usr/share/aicore"
        if dst_share.exists():
            shutil.rmtree(dst_share)
        shutil.copytree(AICORE_SHARE, dst_share)
        # herdr rides at /usr/bin on the live image (staged payload,
        # outside /usr/share/aicore): carry the binary into the target
        # or the installed system's Herdr window has no engine
        # (measured on the 2026-12-10 install-chain retest:
        # NO_HERDR_ON_PATH on a system installed by the fixed
        # installer, while the live image's herdr worked).
        herdr_src = Path("/usr/bin/herdr")
        if herdr_src.exists():
            herdr_dst = TARGET / "usr/bin/herdr"
            shutil.copy2(herdr_src, herdr_dst)
            herdr_dst.chmod(0o755)
        # --- the staged SSH key survives the install: the live
        # image's staged authorized_keys (build-time key, staged
        # under /usr/share/aicore/stage and copied into the target
        # with the share tree above) becomes the installed aicore
        # user's key — no hand-seeding after install. sshd is in
        # the base enable_service list above, so the door is live
        # on first boot.
        ssh_key_carried = False
        if (AICORE_SHARE / "stage" / "authorized_keys").exists():
            inst.arch_chroot(
                "sh -c '"
                "install -d -m700 -o aicore -g aicore "
                "/home/aicore/.ssh && "
                "install -m600 -o aicore -g aicore "
                "/usr/share/aicore/stage/authorized_keys "
                "/home/aicore/.ssh/authorized_keys"
                "'")
            ssh_key_carried = True
            print("SSH_KEY_CARRIED staged authorized_keys -> "
                  "installed aicore ~/.ssh/authorized_keys (700/600)")
        else:
            print("SSH_KEY_ABSENT no staged authorized_keys on the "
                  "live image; the installed system keeps the "
                  "installer's password auth only")
        inst.arch_chroot("sh /usr/share/aicore/layer-src/install-layer.sh")
        # desktop: greetd + the owner's skel configs
        inst.arch_chroot(
            "install -Dm644 /usr/share/aicore/desktop/greetd-config.toml "
            "/etc/greetd/config.toml")
        # arch_chroot execs without a shell: compound strings must be
        # wrapped in sh -c or the shell metacharacters arrive as
        # literal operands (measured: the && chain crashed the
        # installer at exactly this step).
        inst.arch_chroot(
            "sh -c '"
            "install -Dm644 /usr/share/aicore/desktop/hyprland.lua "
            "/home/aicore/.config/hypr/hyprland.lua && "
            "install -Dm644 /usr/share/aicore/desktop/hyprland.conf "
            "/home/aicore/.config/hypr/hyprland.conf && "
            "install -Dm644 /usr/share/aicore/desktop/quickshell/shell.qml "
            "/home/aicore/.config/quickshell/shell.qml && "
            "chown -R aicore:aicore /home/aicore/.config"
            "'")
        # wrappers onto PATH (floor / explain / herdr session /
        # the installer itself, so Install stays discoverable)
        inst.arch_chroot(
            "sh -c '"
            "for w in aicore-floor aicore-explain aicore-herdr; do "
            "install -m755 /usr/share/aicore/bin/$w /usr/local/bin/$w; "
            "done; "
            "install -m755 /usr/share/aicore/install/aicore-install "
            "/usr/local/bin/aicore-install"
            "'")
        inst.enable_service([
            "aicore-census", "aicore-greeter", "aicore-floor",
            "aicore-dashboard", "aicore-firstboot", "aicore-seat",
            "aicore-control",
            "aicore-autoupdate.timer",
            "aicore-kernel-update-state.timer"])

    receipt = {"device": str(dev), "hostname": args.hostname,
               "ssh_key_carried": ssh_key_carried,
               "packages": len(pkgs), "bootloader": "grub",
               "encryption": "none (image-time decision, see header)",
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    print("INSTALL_OK " + json.dumps(receipt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
