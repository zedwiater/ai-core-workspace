# Stop set — freed the PC for the flake build (Zak's authorization, main chat 2026-12-14 ~20:15 ET)

Stopped 2026-12-14 ~20:16 ET, to be restored when the build releases the PC
(or their state noted here):

User units stopped:
- george-14-cpp.service (George production seat — staying down during project
  work is pre-accepted by Zak; still named per receipts discipline)
- llama-gemma.service, llama-qwen3b.service, llama-router.service,
  george-chat.service (the other conduit seats)
- dweller.service + relay.service (wave-sunday harness — stopped under the
  explicit authorization; wave-sunday DATA untouched on /mnt/storage)
- dashboard-serve.service
- hermes-gateway-sbx.service
- mic-watch.service, roam.service
- nomic-embed.service (was crash-looping before the stop; pre-existing fault)
- sensor-ego-v3-dwell.service, ai-mcp-dwell.service
- ALL user timers stopped (31 → 0 active) so stopped units stay down

Docker containers stopped:
- immich_server, immich_machine_learning, homeassistant, music-assistant

NOT stopped (protected / left running):
- frigate-pc + frigate-mosquitto — PROTECTED. Verified recording after the
  stop pass: 41 ffmpeg/frigate processes; fresh segments within 5 minutes
  (hillbilly_front, /media/frigate/recordings/2026-12-15/01/).
- immich_postgres, immich_redis (idle; left up)
- ai-mcp system services (light), sshd, tailscaled, the aicore-build container

Restore (when the build releases the PC):
  systemctl --user start george-14-cpp llama-gemma llama-qwen3b llama-router \
    george-chat dweller relay dashboard-serve hermes-gateway-sbx mic-watch \
    roam sensor-ego-v3-dwell ai-mcp-dwell
  systemctl --user start <the timer fleet>  (or reboot-free: start each .timer)
  docker start immich_server immich_machine_learning homeassistant music-assistant
  (nomic-embed: leave down or start — it was crash-looping before this run)
Restore status: DONE 2026-12-14 ~21:34 ET. All named units restarted and
verified active (george-14-cpp, dweller, dashboard-serve, hermes-gateway-sbx,
mic-watch, roam + the seat organs); 35 user timers active again; dashboard
:8099 -> 200; seat :11434 health -> {"status":"ok"}; immich_server healthy,
homeassistant up; frigate-pc healthy throughout with fresh recordings
(basement_pan + hillbilly_front within 3 min of the check). nomic-embed left
down deliberately: it was crash-looping before this run (pre-existing fault,
named in the seat-cpp manifest). The aicore-build/aicore-rig containers are
stopped; the aicore-nix Docker volume persists for future builds.
