{ lib, pkgs, ... }:
{
  options.aicore.blocks.immich = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
    stack = lib.mkOption { type = lib.types.str; default = "native"; };
  };
  config = {
  # Parity: captured OCI stack is wired in the composition containers module.
  aicore.blocks.immich.stack = "oci-captured";
  };
}
