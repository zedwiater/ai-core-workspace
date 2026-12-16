{ lib, pkgs, ... }:
{
  options.aicore.blocks.docker = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  virtualisation.docker.enable = true;
  # docker_29, not the default docker_28: at the pinned nixpkgs rev, docker
  # 28.5.2 is marked insecure and refuses to evaluate; docker_29 also matches
  # tonight's PC (docker 29.9). Graded 2026-12-14.
  virtualisation.docker.package = pkgs.docker_29;
  virtualisation.oci-containers.backend = "docker";
  };
}
