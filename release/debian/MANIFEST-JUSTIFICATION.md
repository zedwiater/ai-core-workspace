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
| grub-pc | Install path: BIOS bootloader — rides the live system so the copied target can boot itself after a BIOS install (debian-installer runs grub-install from the target) |
| grub-efi-amd64, efibootmgr (installer pool, `aicore-installer.list.binary` — not in the chroot manifest) | Install path: UEFI bootloader + EFI boot-entry tool, downloaded by live-build into the ISO pool for debian-installer to install on UEFI installs. Separate list because grub-pc and grub-efi-amd64 **conflict** in Debian 13 and cannot co-reside in one system (apt solver receipt in the 2026-12-04 build log) — BIOS bootloader in the system, UEFI bootloader in the pool |

Not here, deliberately: no desktop stack in the active manifest (see
`config/package-lists/aicore-desktop.list.chroot.optional`), no GPU/AI stack
(that is AI Core payload, addendum SS2.5 — bundled or net-puller, never apt's
choice), no editors/toolchains no registry function calls.
