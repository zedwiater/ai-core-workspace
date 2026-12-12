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
Owner password: SET DURING INSTALL, never defaulted (Zak's
ruling, 2026-12-11: "Remove the default — password set during
install."). Supplied via --user-password, the
AICORE_OWNER_PASSWORD environment variable, or an interactive
prompt; with none of these the install REFUSES before touching
the disk — an installed system must not come up with a known
credential, and it cannot come up with a usable login without
this step either. The image itself ships no default aicore
password (the live user is password-locked; see
customize_airootfs.sh).
Safety: --yes is required (this WIPES the named disk); the disk
must be a whole block device >= 12 GiB; /dev/sr* and loop devices
are refused. Encryption: NONE in this image — the unlock policy is
decided at image time (standing AIOS rule); this test image ships
unencrypted and says so, a production image can add LUKS here.
"""
import argparse, getpass, json, os, re, shutil, subprocess, sys, time
from datetime import datetime, timedelta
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
    ap.add_argument("--user-password", default=None,
                    help="the owner (aicore) password, set by this "
                         "install; no default exists")
    ap.add_argument("--hostname", default="aicore")
    ap.add_argument("--reboot-window", default=None,
                    help="HH:MM daily window for an owed kernel "
                         "reboot (default 03:30; chosen at "
                         "install, announced 2h ahead)")
    ap.add_argument("--test-link", action="store_true",
                    default=None,
                    help="the Muse Test Link toggle "
                         "('Testing with Muse'): on for this "
                         "install (test builds only)")
    ap.add_argument("--no-test-link", action="store_true",
                    help="turn the Muse Test Link off for "
                         "this install")
    args = ap.parse_args()

    if not args.yes:
        die("refusing without --yes (this wipes the target disk)")
    # --- owner password: a step of the install itself, resolved
    # BEFORE the disk is touched (Zak, 2026-12-11: "Remove the
    # default — password set during install.")
    pw = args.user_password or os.environ.get(
        "AICORE_OWNER_PASSWORD") or None
    if not pw and sys.stdin.isatty():
        pw = getpass.getpass("Set the owner (aicore) password: ")
        if pw != getpass.getpass("Repeat the owner password: "):
            die("owner passwords did not match")
    if not pw:
        die("no owner password supplied (--user-password, "
            "AICORE_OWNER_PASSWORD, or the interactive prompt); "
            "refusing to install a system with a default or "
            "missing credential")
    # --- reboot window: chosen at install, known ever after
    # (Zak's kernel-reboot design, 2026-12-11: the time is set
    # here, and the announcer speaks 2h before it — a scheduled
    # reboot is never a surprise).
    window = args.reboot_window or os.environ.get(
        "AICORE_REBOOT_WINDOW") or None
    if not window and sys.stdin.isatty():
        window = input("Kernel reboot window, HH:MM [03:30]: "
                       ).strip() or None
    window = window or "03:30"
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", window):
        die(f"bad --reboot-window {window!r} (want HH:MM)")
    # --- Muse Test Link: the "Testing with Muse" toggle
    # (the owner's ruling, 2026-12-11). A testing-only door
    # that exists on TEST builds only: the build flavor
    # stamp decides. On a test build the toggle defaults ON
    # (flag / env / prompt can turn it off); on a production
    # build there is no door to toggle. The choice is
    # written into the target's test-link record below, and
    # the greeter's ensure never clobbers it.
    flavor = "production"
    try:
        for ln in open("/etc/aicore/build-flavor.conf"):
            if ln.strip().startswith("BUILD_FLAVOR="):
                v = ln.strip().split("=", 1)[1].strip()
                if v in ("test", "production"):
                    flavor = v
    except Exception:
        pass
    if args.no_test_link:
        test_link = False
    elif args.test_link:
        test_link = True
    else:
        env_tl = os.environ.get("AICORE_TEST_LINK")
        if env_tl is not None and env_tl.strip() != "":
            test_link = env_tl.strip().lower() in (
                "1", "yes", "on", "true")
        elif sys.stdin.isatty() and flavor == "test":
            ans = input("Testing with Muse — let Muse "
                        "reach this machine over your tailnet "
                        "for this test install? [Y/n]: "
                        ).strip().lower()
            test_link = ans not in ("n", "no")
        else:
            test_link = flavor == "test"
    if flavor == "production":
        test_link = False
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
        user = User("aicore", Password(plaintext=pw),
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
        # seat the desktop user in the aicore group NOW, in the
        # chroot where no live session can make usermod refuse:
        # the battery adjust_permissions check reads the
        # supplementary member list, and the greeter per-boot
        # pass races the autologin session (rev4 rig finding).
        inst.arch_chroot("usermod -aG aicore aicore")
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
            "install -Dm644 /usr/share/aicore/desktop/foot.ini "
            "/home/aicore/.config/foot/foot.ini && "
            "install -Dm644 /usr/share/aicore/desktop/gtk-settings.ini "
            "/home/aicore/.config/gtk-3.0/settings.ini && "
            "install -Dm644 /usr/share/aicore/desktop/firefox/profiles.ini "
            "/home/aicore/.mozilla/firefox/profiles.ini && "
            "install -Dm644 "
            "/usr/share/aicore/desktop/firefox/aicore.default/user.js "
            "/home/aicore/.mozilla/firefox/aicore.default/user.js && "
            "chown -R aicore:aicore /home/aicore/.config "
            "/home/aicore/.mozilla"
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
            "aicore-control", "aicore-live-loops",
            "aicore-transcribe", "aicore-cpp-seat",
            "aicore-frigate", "aicore-ha",
            "aicore-autoupdate.timer",
            "aicore-reboot-window.timer",
            "aicore-reboot-announce.timer",
            "aicore-kernel-update-state.timer",
            "aicore-testlink",
            "aicore-goose-bridge", "aicore-goose.socket"])
        # --- the owner-chosen reboot window, written into the
        # target: the conf the announcer reads + the two timer
        # drop-ins (window, and window minus the 2h lead).
        wh, wm = (int(x) for x in window.split(":"))
        lead_t = (datetime(2000, 1, 2, wh, wm)
                  - timedelta(hours=2))
        conf_dir = TARGET / "etc/aicore"
        conf_dir.mkdir(parents=True, exist_ok=True)
        (conf_dir / "update-window.conf").write_text(
            "# Written by aicore-install from the owner's "
            "install-time choice.\n"
            f"REBOOT_WINDOW={window}\n"
            "ANNOUNCE_LEAD_HOURS=2\n")
        for unit, hh, mm in (
                ("aicore-reboot-window", wh, wm),
                ("aicore-reboot-announce", lead_t.hour,
                 lead_t.minute)):
            dd = TARGET / f"etc/systemd/system/{unit}.timer.d"
            dd.mkdir(parents=True, exist_ok=True)
            (dd / "10-window.conf").write_text(
                "[Timer]\nOnCalendar=\n"
                f"OnCalendar=*-*-* {hh:02d}:{mm:02d}:00\n")
        print(f"REBOOT_WINDOW_SET {window} "
              f"(announce at {lead_t.hour:02d}:{lead_t.minute:02d})")
        # --- the owner's Test Link choice, written into the
        # target's state: the record test-link.py reads. The
        # greeter's ensure never clobbers an existing record,
        # so the install-time choice stands until the owner
        # changes it with aicore-test-link on|off.
        tl_dir = TARGET / "var/lib/aicore"
        tl_dir.mkdir(parents=True, exist_ok=True)
        if flavor == "production":
            tl_rec = {"mode": "absent", "enabled": False,
                      "flavor": "production",
                      "source": "installer",
                      "reason": "production build — the Muse "
                                "Test Link is a test-build "
                                "door and does not exist here"}
            tl_receipt = "absent-production"
        else:
            tl_rec = {"mode": "testing-with-Muse",
                      "enabled": bool(test_link),
                      "flavor": "test", "source": "installer",
                      "toggle": "Testing with Muse",
                      "serve_state": "not-started"}
            tl_receipt = "on" if test_link else "off"
        (tl_dir / "test-link.json").write_text(
            json.dumps(tl_rec, indent=1) + "\n")
        print(f"TEST_LINK_SET {tl_receipt} (flavor={flavor})")

    receipt = {"device": str(dev), "hostname": args.hostname,
               "owner_password_set": True,
               "test_link": tl_receipt,
               "reboot_window": window,
               "reboot_announce_lead_hours": 2,
               "ssh_key_carried": ssh_key_carried,
               "packages": len(pkgs), "bootloader": "grub",
               "encryption": "none (image-time decision, see header)",
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    print("INSTALL_OK " + json.dumps(receipt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
