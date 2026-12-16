# Secrets — provisioned at first boot, never in the image

The Nix store is world-readable, so **no secret is ever baked into the image**.
`pc.yaml` in this directory is sops ciphertext only.

Lifecycle:
1. **Build host**: `build-os.sh` step 0 generates a *throwaway* age key, writes
   `pc.yaml` with the literal value `REPLACE-ME` for every key, and shreds the
   private half. The image therefore builds and boots with secrets that
   authenticate nothing.
2. **Install (Zak's hands)**: generate the machine's own age key at
   `/var/lib/sops-nix/age-key.txt`, then `sops secrets/pc.yaml` and replace the
   REPLACE-ME values with the real ones (OpenRouter key, Tailscale auth key,
   Frigate RTSP creds as an env file, Immich DB password as an env file, HA
   secrets.yaml content). The key is typed by Zak on the machine — never
   through chat, never through Muse.
3. **Boot**: the composition's `aicore-secrets` service (modules/secrets.nix —
   sops + age, agenix-class, hand-rolled after sops-nix's tooling failed to
   build against the pinned nixpkgs' Go) decrypts to `/run/secrets/*`;
   services read from there (Hermes via EnvironmentFile, Tailscale via
   authKeyFile, containers via environmentFiles, HA via the placed
   secrets.yaml).

Declared secret needs live in the atoms' manifests (`needs: sops:<name>
(provisioned at first boot)`): hermes → openrouter-api-key, tailscale →
tailscale-auth-key, frigate → frigate-env, immich → immich-env,
home-assistant → ha-secrets. A build that embeds a secret value **fails its
own receipt** (checked: the image closure is grepped for key shapes in the
build report).
