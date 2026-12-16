# Install path — flake OS onto the PC (Zak's step, on his word)

Building authorises nothing. This path runs when Zak says install, the way the
laptop was done: Muse prepares, Zak's hands do the disk work.

## 0. Before anything touches a disk
- [ ] Boot the ISO (`aicore-flake-os-20261214.iso`) on the target.
- [ ] **Verify the source**: `nix run .#task-verify-source -- /path/to/iso`
      must print `VERIFY_SOURCE_OK`. (Gate owed since the 2026-12-13 corrupt
      stick: partitioning never precedes verification again.)
- [ ] Confirm nobody is mid-session on the PC and wave-sunday's state is
      snapshotted (its home is /mnt/storage — untouched by this install).

## 1. Partition the NVMe only (sda/sdb are NOT touched)
- Labels per `hosts/pc.nix`: root partition label `nixos` (btrfs, subvol `@`),
  ESP label `BOOT` (vfat). /mnt/storage (sda1) and /mnt/community-storage
  (sdb1) keep their filesystems and data — persists by placement.

## 2. Re-provision root-disk state (from the old root or its backup)
| State | From (old root) | To |
|---|---|---|
| George code + state (52G) | `~/george-lab` | same path |
| Hermes agent + state | `~/.hermes`, `~/.local/state/hermes`, `~/sbx-metal-stageB` | same paths |
| AI Core rings | `/opt/ai-core` | same path |
| HA config + DB | `~/homeassistant/config` | `/srv/aicore/homeassistant` (minus secrets.yaml — sops places it) |
| Frigate config | `~/frigate-pc/config/config.yml` | `/srv/aicore/frigate/config/` |
| Immich DB + ML cache | docker volumes | `/srv/aicore/immich/{postgres,ml-cache}` (volume export) |
| Music Assistant data | container data | `/srv/aicore/music-assistant` |
| Timer unit files | `~/.config/systemd/user/*.timer` | same path |
| Desktop config | `~/.config/hypr` etc. | same path |

## 3. Secrets (Zak's hands)
- [ ] `age-keygen -o /var/lib/sops-nix/age-key.txt`
- [ ] `sops secrets/pc.yaml` — replace every REPLACE-ME with the real value
      (OpenRouter key typed by Zak on the machine; Tailscale auth key;
      frigate-env / immich-env as KEY=VALUE lines; ha-secrets as HA's
      secrets.yaml content).
- [ ] Set the dezritawre password (`passwd` in the installed system) — no
      password exists in the image by design.

## 4. Install
```
nixos-install --flake /path/to/ai-core-flakes#pc --root /mnt
```

## 5. First boot = the grade
Run the parity checklist (dashboard :8099 answers, seat :11434 health, HA
:8123 serves, Frigate UI :8971 up, sshd key-only, tailscaled up, Hermes
gateway active, test-link endpoint answering on the tailnet IP, loops'
timers listed). Any leg needing a repair pass = the criterion FAILED;
report it, don't patch silently.

## Rollback
The old Omarchy root is replaced only at step 4; until then it boots as
tonight. After install, the previous generation is one boot-menu entry back
(and /mnt/storage was never written).
