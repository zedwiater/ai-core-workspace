# SOP — Kernel command line on the Omarchy PC (limine)

## PLAIN
To change a boot parameter on Zak's PC: add it in `/etc/default/limine`, rebuild with
`limine-mkinitcpio`, and check it landed in `/boot/limine.conf`. Or just run the task:
`nix run .#task-limine-cmdline -- <param>`. Two traps, both already paid for once:
do NOT edit `/etc/kernel/cmdline` (it is ignored), and do NOT hand-edit
`/boot/limine.conf` (it is regenerated and your edit evaporates).

## PRECISE
Host: Omarchy (Arch, limine bootloader). Rule (AGENTS.md, 2026-12-14): kernel cmdline
additions go in /etc/default/limine as KERNEL_CMDLINE[default]+=" <param>", then
limine-mkinitcpio. /etc/kernel/cmdline is IGNORED once += lines exist; hand edits to
/boot/limine.conf are regenerated away. Verify in /proc/cmdline after reboot
(behavioral grade over following days for the parameter itself).
Worked example: amdgpu.lockup_timeout=10000 (landed 2026-12-14, verified in
/proc/cmdline on kernel 7.2.15-1-omarchy).
This SOP is versioned with the task it describes: task-limine-cmdline.
