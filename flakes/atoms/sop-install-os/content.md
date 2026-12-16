# SOP — Install the flake OS (PC)

## PLAIN
1. Boot the ISO. 2. Run `nix run .#task-verify-source -- <iso>` against the install
media — before anything touches a disk. 3. Partition the NVMe (labels per
hosts/pc.nix), mount /mnt/storage and /mnt/community-storage UNTOUCHED.
4. Re-provision root-disk state (george-lab, HA config, Frigate config, Immich DB
volumes) from the old root or its backup. 5. Generate the machine age key, write the
real secrets with sops (Zak's hands for the OpenRouter key), 6. nixos-install --flake.
7. First boot: run the parity checklist. A first boot that needs a repair pass FAILS.

## PRECISE
Gates owed since 2026-12-13 and binding here: source verified end-to-end before
partitioning (the corrupt-stick lesson); full-decompress squashfs check in the rig.
Secrets: the image contains only REPLACE-ME sops ciphertext for a throwaway key;
real values are encrypted to the machine's own age key at install (see
explainer-secrets). Install is Zak's step, on his word — building authorises nothing.
State legs per function are named in each atom's manifest (captured-from-records /
re-provisioned-by-script / persists-by-placement / NOT-CARRIED).
