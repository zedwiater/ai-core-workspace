# VARIANT - browser-mode (2026-12-06)

A NAMED VARIANT of release/debian (the headless poolfix tree), built
for one purpose: Zak tests the AI Core OS on the laptop tomorrow
morning (2026-12-07) with a local browser surface, because the webui
(:8099) is the main interface and the headless image has no browser.

Deltas vs release/debian - nothing else changes:
1. config/package-lists/aicore-desktop.list.chroot: the headless
   trees OPTIONAL desktop list (xserver-xorg-core, xinit, openbox,
   xterm) ACTIVATED, plus xserver-xorg-input-libinput, lightdm,
   lightdm-gtk-greeter, firefox-esr, fonts-dejavu-core (justified
   inline in the list).
2. config/includes.chroot/etc/lightdm/lightdm.conf.d/
   50-aicore-browsermode.conf: live user autologin into openbox.
3. config/includes.chroot/etc/xdg/openbox/autostart: when the
   loopback dashboard answers, Firefox ESR opens on
   http://127.0.0.1:8099 - kiosk-lite (normal chrome), not locked.

The headless release/debian tree is untouched and stays the
production default. Record: ai-core-dashboard/release-20261203/
debian/BROWSER-MODE-VARIANT-20261206.md.

## REBUILD - browsermode2 (2026-12-08)

Zak live-booted the 2026-12-06 image on the real laptop: boot +
dashboard PASS, but the boot log showed five firmware -2 lines (no
WiFi blob, no i915 DMC, no BT firmware, no SOF firmware, no
regulatory.db) and the session had no panel/tray, no brightness
control, and no in-session terminal (record:
results/2026-12-08-live-boot-laptop-metal.md). Zak's order: "re
build with proper live os feel and resources." This rebuild, same
variant tree, adds:

4. FIRMWARE (config/package-lists/aicore-firmware.list.chroot +
   build.sh archive areas gain non-free-firmware):
   firmware-iwlwifi, firmware-misc-nonfree, firmware-sof-signed,
   wireless-regdb - the named blobs verified present in the
   squashfs /lib/firmware (rebuild record).
5. LIVE-OS FEEL (desktop list additions, justified inline):
   tint2 (panel + tray + battery applet + launchers),
   network-manager + network-manager-gnome (WiFi join from the
   tray; polkit rule 50-aicore-network.rules pre-grants the live
   user), pipewire + pipewire-pulse + pipewire-alsa + wireplumber
   + alsa-utils + volumeicon (audio stack + panel volume),
   brightnessctl + sxhkd (Chromebook top-row keys:
   brightness/volume/mute + Ctrl+Alt+T terminal;
   etc/xdg/aicore/sxhkdrc). Openbox autostart launches the
   session services before the browser.
6. QUEUED PAYLOAD (STAGE-PAYLOAD.md): /usr/bin/herdr (pinned
   PC-reference v0.9.5), /usr/share/aicore/payload/registry.json
   (106 cards) + GLOSSARY.md (CLI spec S9.8), the explainer
   harness at /usr/share/aicore/harness/ with aicore-explain +
   aicore-floor wrappers in /usr/local/bin.

Unchanged: unattended timeouts, installer + both grub pool lists,
aicore layer units, greeter/floor, browser-mode autostart.
Dashboard bind: still 0.0.0.0 in dashboard.py - that code is
ACORE's, not forked; the autostart URL is loopback and the bind
fix stays on ACORE's gap list (rebuild record).
Record: ai-core-dashboard/release-20261203/debian/
BROWSER-MODE-REBUILD-20261208.md.
