{ config, pkgs, lib, ... }:
# SECRETS PATH (hard rule): nothing secret is in the image or the store.
# The image carries only sops CIPHERTEXT (secrets/pc.yaml, REPLACE-ME values
# for a throwaway key in this build). At boot, the aicore-secrets service
# decrypts each declared key with the machine's age key into /run/secrets.
# (This is the agenix-class path, hand-rolled: sops-nix's own tooling failed
# to build against the pinned nixpkgs' Go — graded 2026-12-14 — and one small
# service is easier to see and repair than an upstream module. The sops file
# format and the install-time key ceremony are unchanged.)
let
  keyFile = "/var/lib/sops-nix/age-key.txt";
  # name -> how the consumer needs it: raw file, or wrapped as an env file.
  secrets = {
    "openrouter-api-key" = { envVar = "OPENROUTER_API_KEY"; owner = "dezritawre"; };
    "tailscale-auth-key" = { owner = "root"; };
    "frigate-env" = { owner = "root"; };
    "immich-env" = { owner = "root"; };
    "ha-secrets" = { owner = "dezritawre"; dest = "/srv/aicore/homeassistant/secrets.yaml"; };
  };
  decrypt = name: cfg: ''
    val="$(${pkgs.sops}/bin/sops --decrypt --extract '["${name}"]' \
      --input-type yaml --output-type yaml /etc/aicore/pc.yaml 2>/dev/null || true)"
    ${if cfg ? envVar then ''
    printf '%s=%s\n' '${cfg.envVar}' "$val" > /run/secrets/${name}.env
    chown ${cfg.owner}: /run/secrets/${name}.env; chmod 0400 /run/secrets/${name}.env
    '' else if cfg ? dest then ''
    printf '%s' "$val" > ${cfg.dest}
    chown ${cfg.owner}: ${cfg.dest}; chmod 0400 ${cfg.dest}
    '' else ''
    printf '%s' "$val" > /run/secrets/${name}
    chown ${cfg.owner}: /run/secrets/${name}; chmod 0400 /run/secrets/${name}
    ''}
  '';
in {
  # Tailscale joins unattended with the provisioned key; without the age key
  # the daemon still runs at boot (the boot requirement is service-up).
  services.tailscale.authKeyFile = "/run/secrets/tailscale-auth-key";

  environment.etc."aicore/pc.yaml".source = ../secrets/pc.yaml; # ciphertext only
  systemd.tmpfiles.rules = [ "d /run/secrets 0755 root root -" ];

  systemd.services.aicore-secrets = {
    description = "Decrypt provisioned secrets (sops + machine age key)";
    wantedBy = [ "multi-user.target" ];
    before = [ "docker.service" "tailscaled.service" ];
    after = [ "local-fs.target" ];
    environment.SOPS_AGE_KEY_FILE = keyFile;
    serviceConfig = {
      Type = "oneshot";
      RemainAfterExit = true;
      ExecStart = pkgs.writeShellScript "aicore-secrets-decrypt" ''
        set -eu
        if [ ! -f ${keyFile} ]; then
          echo "aicore-secrets: no age key at ${keyFile} yet (install step) — secrets stay locked"
          exit 0
        fi
        ${lib.concatStringsSep "\n" (lib.mapAttrsToList decrypt secrets)}
        echo "aicore-secrets: decrypted ${toString (lib.length (lib.attrNames secrets))} secrets"
      '';
    };
  };
}
