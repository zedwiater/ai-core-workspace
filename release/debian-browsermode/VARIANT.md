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
