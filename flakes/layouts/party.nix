# Generated from layouts/layouts.json — do not hand-edit.
{ lib, ... }:
{
  environment.etc."aicore/layout".text = "party\n";
  systemd.user.services = lib.genAttrs [ "george-14-cpp" "llama-gemma" "llama-qwen3b" "llama-router" "george-chat" "dweller" "relay" "dashboard-serve" "hermes-gateway-sbx" "mic-watch" "roam" "sensor-ego-v3-dwell" "ai-mcp-dwell" ] (_: { enable = lib.mkForce false; wantedBy = lib.mkForce []; });
  systemd.services = lib.genAttrs [ "ai-mcp-coding" "ai-mcp-files" "ai-mcp-memory" "ai-mcp-shell" "ai-mcp-sound" "ai-mcp-vision" "ai-mcp-voice" "ai-mcp-web" ] (_: { enable = lib.mkForce false; wantedBy = lib.mkForce []; });
  systemd.user.timers = lib.genAttrs [ "dashboard-collect" "held-logic" "ha-assumption-feed" "sensor-ego-v3-dwell-t" "hermes-backup" "sensor-ego-v3-subconscious" ] (_: { enable = lib.mkForce false; wantedBy = lib.mkForce []; });
  aicore.activeContainers = lib.mkForce [ "frigate" "frigate-mosquitto" "homeassistant" "music-assistant" "immich-server" "immich-machine-learning" "immich-postgres" "immich-redis" ];
}
