# Install plan — flake OS on the extra SSD (sdb), dual-boot probation

**Status: PREP COMPLETE 2026-12-16 — the install itself runs later, with Zak
home. First-boot secrets are by Zak's hands. Building and prepping authorise
nothing; this plan executes on Zak's word, like every install on this line.**

Zak's ruling (2026-12-16): the flake OS installs on the PC's extra SSD and
dual-boots beside Omarchy. Omarchy stays the default boot and is never
modified. The flake OS earns the whole machine by testing — or it doesn't,
and Omarchy keeps it.

## The target disk, as receipted 2026-12-16

- `/dev/sdb` — TeamGroup TM8PS7 512G SSD (476.9G), today mounted at
  `/mnt/community-storage` as a **whole-disk ext4 filesystem, no partition
  table** (LABEL=`CommunityStorage`, UUID `60496797-3d46-4699-9491-bcb3854c849c`).
- The NVMe (Kingston 500G) carries Omarchy: `nvme0n1p1` = /boot (vfat, Limine,
  **no fs label**), `nvme0n1p2` = LUKS root. **The NVMe is not touched by this
  install at any step.**
- `/mnt/storage` (sda1, 3.6T ext4, ~1.2T free) is the swing space for the
  kept-files move-aside and is otherwise untouched.

## Prep already done (2026-12-16, receipts in the run report)

- **Space freed on sdb:** the classic-line clone-proof guest disks were
  deleted (lab, archlab, archtest, lapclone, pcclone, bm6inst, bm6fin,
  bm6live, rig41/archrev41 — all verified not in use; every virsh domain was
  shut off). `df`: **13G free → 174G free** (271G still used by kept files).
- **Tree retarget:** new named variant in `~/ai-core-flakes` —
  `hosts/pc-sdb.nix` (imports `hosts/pc.nix`, replaces only the disk layout)
  + `nixosConfigurations.pc-sdb`, `packages.iso-sdb`, and a
  `pc-sdb-evaluates` check in `flake.nix` (backup: `flake.nix.pre-sdbvariant`).
  Verified: `pc` and `pc-sdb` both evaluate to toplevel derivations; the
  registry check still reports exactly its two designed held items
  (atoms `router` / `task-router`, unregistered on purpose) and nothing else.

## Partition layout for sdb (GPT)

| Part | Size | Type | Format | Label | Mounts at |
|---|---|---|---|---|---|
| sdb1 | 1G | EF00 (ESP) | vfat | `AICOREBOOT` | `/boot` |
| sdb2 | 160G | 8300 | btrfs, subvol `@` | `nixos` | `/` |
| sdb3 | rest (~315G) | 8300 | ext4 | `CommunityData` | `/mnt/community-storage` |

Why these labels: `hosts/pc-sdb.nix` mounts by label. The 2026-12-16 label
census shows no `BOOT` and no `nixos` label anywhere on the NVMe, and the sdb
ESP gets the distinct label `AICOREBOOT` so no by-label path can ever be
ambiguous across the two boots. `/mnt/storage` stays `/dev/sda1`, as in
`hosts/pc.nix`. Root at 160G is a probation size: the composition's store plus
generations fit with headroom (weekly GC, 30d, is already in the base); the
earn-the-machine endgame re-partitions the NVMe per `INSTALL.md` anyway.

## Kept files — the move-aside (their safety is explicit)

sdb's filesystem starts at offset 0 with no partition table, so a GPT + ESP
**cannot** be carved in place in front of it, and shrinking the ext4 in place
still leaves nowhere for a partition table. The kept files therefore move
aside and come back. Nothing is deleted at any point in this plan.

Kept (everything currently on sdb after the 2026-12-16 cleanup, ~271G):
`models/` (Qwen3-30B GGUF, 18G), `archrev42.tgz` (2.9G), `vms/backups/hermes`
(30G), `vms/iso/` (win11 + virtio-win ISOs, 8.8G), `vms/win11-sims4.qcow2`
(13G), `vms/george/images/` (classic ISO collection, 57G), the remaining
`vms/george/` rig dirs and grading evidence (~128G), both `aicore-xfer.img`
copies, `vms/george/seeds|run`, `tmp-guestfs`, `lost+found`.

1. `rsync -aH /mnt/community-storage/ /mnt/storage/community-storage-hold-20261216/`
2. **Verify the hold before anything else proceeds:** `du` totals match,
   file counts match, sha256 spot-checks on the models GGUF and
   `archrev42.tgz` match their pre-move values.
3. Partition + format sdb per the layout above.
4. Mount sdb3, rsync the hold back into it, verify counts again.
5. **The hold copy on /mnt/storage stays** until Zak's first-boot grade
   passes. Deleting it is a separate word from Zak, after the earn test —
   it is also the rollback source (below).

## Bootloader approach

- The installed system uses the composition's own bootloader —
  **systemd-boot** (`modules/host.nix`) — installed to **sdb's own ESP**
  (`/boot` = sdb1 in the `pc-sdb` config). It boots the flake OS alone,
  independent of the NVMe.
- **One entry is added to the existing Limine config** on `nvme0n1p1`
  (`/boot/limine.conf`, sudo step): a chainload entry pointing at the sdb
  ESP's `\EFI\systemd\systemd-bootx64.efi`, addressed by the sdb ESP's
  partition UUID so it can never resolve to the wrong disk. Before the edit,
  `limine.conf` is backed up to `limine.conf.pre-aicore-sdb`.
- **Omarchy's entry and Limine's default/timeout are not modified.** At boot,
  Zak picks the flake OS from the Limine menu; doing nothing boots Omarchy,
  exactly as tonight.
- Fallback pick path: systemd-boot registers its own EFI entry
  (`canTouchEfiVariables` is on in the base), selectable from the firmware
  boot menu. After install, `efibootmgr` order is checked and Limine must
  still be first/default — if systemd-boot's entry jumped the queue, that is
  reported and corrected as a named step, never silently.
- The dual-boot is only called ready after a **cold boot test of both
  entries**: Limine → Omarchy (default path, unchanged) and Limine → flake OS.

## Install steps, in order (the install run — not this prep)

0. **Verify the source.** Boot the installer ISO on the PC and run
   `nix run .#task-verify-source -- /path/to/iso` — it must print
   `VERIFY_SOURCE_OK` before anything touches a disk. (Gate owed since the
   2026-12-13 corrupt stick; it stays.) Either the Dec 15 ISO or a rebuilt
   `iso-sdb` can serve as the live environment — the target configuration
   comes from the tree checkout in step 7, which carries the variant.
1. Pre-flight census: `lsblk -f` — confirm sdb is the TeamGroup 512G by
   model, confirm the label census is unchanged (no new `nixos`/`AICOREBOOT`
   collisions), confirm /mnt/storage free ≥ 300G for the hold.
2. Kept-files move-aside + verification (above).
3. Partition and format sdb (layout above); create btrfs subvolume `@`.
4. Restore kept files into sdb3; verify counts.
5. Mount the install root: sdb2 `@` at `/mnt`, sdb1 at `/mnt/boot`,
   sda1 at `/mnt/mnt/storage`, sdb3 at `/mnt/mnt/community-storage`.
6. Re-provision root-disk state per the `INSTALL.md` step-2 table
   (george-lab, Hermes, /opt/ai-core, HA config, Frigate config, Immich
   volumes, …). **Dual-boot difference:** the source is the *live* Omarchy
   root on the NVMe — state is **copied, never moved**; Omarchy keeps
   everything it needs for its own boots.
7. Secrets — Zak's hands (below).
8. `nixos-install --flake ~/ai-core-flakes#pc-sdb --root /mnt`
9. Bootloader finish: back up `limine.conf`, add the one chainload entry,
   `efibootmgr` order check, reboot, cold-boot test of both entries.
10. First boot = the grade (below). A first boot that needs a repair pass
    FAILS the criterion — report it, don't patch silently.

### Zak's hands (first boot / install)

- `age-keygen -o /var/lib/sops-nix/age-key.txt` on the installed system.
- `sops secrets/pc.yaml` — replace every REPLACE-ME with the real value
  (OpenRouter key typed by Zak on the machine; Tailscale auth key;
  frigate-env / immich-env; HA secrets.yaml content).
- Set the `dezritawre` password (`passwd`) — no password exists in the image
  by design.
- The physical reboots and the Limine menu pick; the Omarchy LUKS passphrase
  stays exactly the habit it is tonight.

## Test / earn hooks — what the guest graded maps to what metal must prove

The staging guest already graded the composition's shape (8/8 containers,
8/8 rings, dashboard :8099 → 200). On metal, the same checklist runs against
real hardware and real secrets — and two legs the guest *could not* grade
become gradable for the first time:

- Parity checklist: dashboard :8099, seat :11434 health, HA :8123,
  Frigate UI :8971, sshd key-only, tailscaled up, Hermes gateway, test-link
  endpoint on the tailnet IP, loop timers listed.
- **HA legs for real:** in the guest they ran on a placeholder token
  (ungraded by design). On metal, with Zak's real secrets in place, HA
  control either works or the leg fails — this is a first-class earn input.
- **Frigate recording on real cameras**, all six, fresh segments landing —
  including whether the basement trio's ffmpeg crash-loop follows the
  composition or stays behind on the Omarchy side's config.
- **Dictation and the transcripts surface** — the two functions that failed
  Zak's hands-on laptop test on the classic build get an explicit attempt
  on metal; a beep-and-nothing dictation or an unfindable transcript is a
  failed leg, named as such.
- **Shared-drive check before leaving it running:** both boots mount
  /mnt/storage. Confirm which Frigate/George paths the metal boot actually
  writes (its own /srv state per the tree design) so a test boot can never
  scribble on production state that placement-shares the drive.
- Not earn criteria: the router (still unregistered, held for Zak's word —
  not in this build), and anything on the laptop/Pi node classes (§16/§18
  are separate compositions).

**Earn = Zak's hands-on verdict after the checklist.** Until he gives it,
Limine's default stays Omarchy. If he gives it, the endgame is the
`INSTALL.md` NVMe path as its own ruled step — this plan does not pre-decide
it.

## Rollback

At every point, Omarchy is one untouched default boot away. Full rollback to
today's exact state:

1. Restore `/boot/limine.conf` from `limine.conf.pre-aicore-sdb` (removes
   the one added entry); remove the systemd-boot EFI entry if one was
   created (`efibootmgr -B` from the Omarchy side).
2. Wipe sdb back to a single whole-disk ext4 (LABEL `CommunityStorage`) and
   rsync the kept files back from
   `/mnt/storage/community-storage-hold-20261216/`.
3. Nothing on the NVMe, /mnt/storage's own contents, or any production
   service was modified by the install or by this rollback.

## Named remaining tree work (not done in this prep — reported, not forced)

- `tools/gen_atoms.py` (storage atom text) and `tools/gen_tasks_knowledge.py`
  (`sop-install-os`) still describe the NVMe-only path ("Partition the NVMe",
  "the install path keeps /mnt/storage and /mnt/community-storage
  untouched"). The atoms are **generated** from these tools, so updating them
  means a generator edit + regen + re-grade pass — a separate, deliberate
  step. Until then, this plan + `hosts/pc-sdb.nix` carry the sdb path's
  design, and tree `INSTALL.md` remains the NVMe path's document.
- `FLAKE-REGISTRY.md` does not yet list the `pc-sdb` variant (same docs
  pass).
- `packages.iso-sdb` is declared and its host config evaluates; the ISO
  image itself is **not built** in this prep — building it is install-run
  work (or the Dec 15 ISO serves as the live environment, per step 0).
