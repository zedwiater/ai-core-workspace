{ lib, ... }:
{
  options.aicore.blocks.task-headroom.present = lib.mkOption { type = lib.types.bool; default = true; };
  # Task flakes are apps, not system config: the module only marks presence.
}
