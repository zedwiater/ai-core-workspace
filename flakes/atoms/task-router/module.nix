{ lib, ... }:
{
  options.aicore.blocks.task-router = {
    present = lib.mkOption { type = lib.types.bool; default = true; };
  };
  config = { aicore.blocks.task-router.present = true; };
}
