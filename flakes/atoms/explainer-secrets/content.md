# Explainer — Secrets provision at first boot, never in the image

## PLAIN
The Nix store is world-readable: anything baked into the image can be read by
anyone with the image. So the image contains NO secrets — only locked boxes
(sops-encrypted REPLACE-ME placeholders for a throwaway key). At install, the
machine gets its own age key, Zak fills the real values once (his hands, his
keyboard), and services read their keys from /run/secrets at boot. A build that
embeds a secret fails its own receipt.

## PRECISE
Path: sops-nix (composition input) + age. Declared secret needs live in the atoms'
manifests (needs: sops:<name> (provisioned at first boot)): openrouter-api-key
(hermes), tailscale-auth-key (tailscale), ha-secrets (home-assistant), plus
per-service provider credentials (music-assistant, immich admin) as seated.
sops.defaultSopsFile = secrets/pc.yaml; age key at /var/lib/sops-nix/age-key.txt
(generated at install, never in the image, never in git).
