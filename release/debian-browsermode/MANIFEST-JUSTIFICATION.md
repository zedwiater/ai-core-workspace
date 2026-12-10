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

## Browser-mode variant additions (2026-12-06, completed 2026-12-08)

| Package | Registry function |
|---|---|
| xserver-xorg-core, xinit, openbox, xterm | The graphical session itself (dashboard-as-desktop surface) + the in-session terminal |
| xserver-xorg-input-libinput | Keyboard/pointer under Xorg (xserver-xorg-core pulls no input driver) |
| lightdm, lightdm-gtk-greeter | Session start / live autologin |
| firefox-esr | THE browser - the webui is the main interface; browser mode renders it locally |
| fonts-dejavu-core | Legible desktop/browser text |
| firmware-iwlwifi | Network pipe on Intel WiFi hardware: iwlwifi-QuZ-a0-hr-b0-77.ucode (the laptop's card; no blob = no WiFi, metal receipt 2026-12-08) |
| firmware-misc-nonfree | i915/kbl_dmc_ver1_04.bin (display power states) + intel/ibt-19-0-4.sfi (Bluetooth radio) |
| firmware-sof-signed | SOF audio firmware + topology (sof-audio-pci-intel-cnl) - sound hardware enablement |
| wireless-regdb | regulatory.db - the WiFi regulatory database the kernel requests at radio init |
| tint2 | Desktop session surface: panel, system tray, battery/power indicator, launchers - one package, four named session functions |
| network-manager, network-manager-gnome | Network pipe's desktop face: join WiFi from the tray (nm-applet); NM manages interfaces the layer only consumes |
| pipewire, pipewire-pulse, pipewire-alsa, wireplumber | Audio service stack (Debian 13 shelf): SOF firmware's userspace; Pulse/ALSA compatibility for applets |
| alsa-utils | Mixer of record (amixer/alsamixer) for the audio pipe |
| pavucontrol | The mixer window (audio pipe's desktop face); the panel volume readout is a tint2 executor over wpctl (volumeicon is not in trixie - build receipt 2026-12-08) |
| brightnessctl | Backlight control - answers the Chromebook brightness keys (display state write) |
| sxhkd | Keybinding daemon: binds XF86 brightness/volume/mute keys + Ctrl+Alt+T terminal without forking openbox's stock rc.xml |

Not here, deliberately: no desktop stack in the HEADLESS tree's active
manifest (the browser-mode variant carries its own desktop list), no GPU/AI stack
(that is AI Core payload, addendum SS2.5 — bundled or net-puller, never apt's
choice), no editors/toolchains no registry function calls.

## Browsermode4 additions (2026-12-10, from the browsermode3 metal verdicts)

New list `aicore-browsermode4.list.chroot` — each package's named
item is in that file's header comments (installer launcher B6,
bluez/blueman B7, jgmenu B8, pcmanfm C9, mpv C9, obs-studio C10,
flameshot C10, yad A5, fswebcam D14, pulseaudio-utils A1,
fonts-inter + fonts-jetbrains-mono A2/A3). Bitwarden is NOT a
Debian package: it is staged payload (official .deb, see
STAGE-PAYLOAD.md) with a web-vault fallback launcher. feh was
considered for the wallpaper and rejected — pcmanfm already
carries the desktop (one tool per job).

## Browsermode5 additions (2026-12-10, the BM4 full-scope fix list)

New list `aicore-browsermode5.list.chroot` — each package answers
a graded FAIL in BM4-FULL-SCOPE-TEST-20261210.md:

| Package | Registry function |
|---|---|
| alacritty | The default terminal (item 5): the Herdr/Adjust/Ask doors' host; Ctrl+Shift+C/V copy/paste by default. Replaces xterm at the doors (xterm stays installed as a fallback) |
| xclip, xsel | Clipboard tooling for scripts and the terminal (item 5 / 5.4 FAIL — the image shipped none, and the Tailscale auth URL could not be copied, M7) |
| vim | Makes the shipped vim.desktop entry true (7.6 FAIL: only vim-tiny was installed) |
| ace-of-penguins | Games surface (item 10 / 7.3 FAIL): a small X11 card/puzzle set with its own menu entries |
| bsdgames | Games surface: the classic text-game shelf, kilobytes |
| gnome-sudoku | Games surface: one recognisable modern desktop game |
