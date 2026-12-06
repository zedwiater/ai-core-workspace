# Manifest justification — every package, the registry function that calls it

| Package | Registry function (spec SS2) |
|---|---|
| systemd, systemd-sysv | Layer itself: all AI Core services are systemd units (base-agnostic layer shape) |
| linux-image-amd64 | Kernel (Layer 1 substrate) |
| live-boot, live-config | Live image boot + live session config (the twin's install path: live image -> greeter setup, addendum SS2.6) |
| dbus | Service bus under polkit + system services (state reads) |
| polkitd | Privilege policy engine for /etc/polkit-1/rules.d/49-aicore.rules |
| sudo | Owner's-hand hold surface (/etc/sudoers.d/aicore) — present so the hold is real and visible |
| python3 | Census, floor, dashboard serve, semantic index — all stdlib-only house code |
| curl | Browsing/internet-search pipe + payload net-puller fetch + health checks |
| ca-certificates | TLS verification for search, backup, net-puller (hash-check is separate; TLS is transport) |
| openssh-server | Servable-everywhere / remote control board door (dashboard + CLI) |
| openssh-client | Backup + remote pipes' transport |
| rsync | Backup pipe (what/where/when, receipted) |
| sqlite3 | Semantic index state read/inspection CLI (index store is sqlite via python3 stdlib) |
| procps | State reads (ps/uptime) for registry + gaming launcher state |
| iproute2 | Network state read (router/index pipes) |
| iputils-ping | Network reachability state read |
| util-linux | System state reads (lsblk, mount) for census + backup |
| git | Updates pipe (propose -> apply -> revert) + guidance corpus transport |
| jq | Registry/delta JSON state reads by shell pipes |
| locales, kbd, console-setup | Console legibility at first boot (greeter is a console surface on the CLI segment) |
| grub-pc, grub-efi-amd64, efibootmgr (installer pool, `aicore-installer-pc.list.binary + aicore-installer-efi.list.binary` — NOT in the chroot manifest) | Install path: bootloader selected by debian-installer per firmware — BIOS installs get grub-pc, UEFI installs get grub-efi-amd64 + efibootmgr, both downloaded by live-build into the ISO pool for offline install. The live system carries NEITHER bootloader: it boots from the ISO's own isolinux/GRUB, and a grub-pc riding the live system broke UEFI installs (grub-installer must purge it from the target; its purge asks a debconf question the non-interactive in-target context cannot answer — prerm exit 10, UEFI-TEST-20261204.md). Pool-only also resolves the Debian 13 grub-pc/grub-efi-amd64 conflict: they never co-reside |

Not here, deliberately: no desktop stack in the active manifest (see
`config/package-lists/aicore-desktop.list.chroot.optional`), no GPU/AI stack
(that is AI Core payload, addendum SS2.5 — bundled or net-puller, never apt's
choice), no editors/toolchains no registry function calls.
