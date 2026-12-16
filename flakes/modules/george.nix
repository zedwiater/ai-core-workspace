{ config, pkgs, lib, ... }:
# The resident fleet, wired from the live capture (inventory/15-units-detail.txt).
# Code state legs: ~/george-lab (52G) and ~/.hermes are root-disk state,
# re-provisioned by the install path; /mnt/storage/wave-sunday persists by
# placement (~/wave-sunday is a symlink to it). Units run as dezritawre user
# services, exactly as tonight.
let
  home = "/home/dezritawre";
  cc = "${home}/george-lab/conduit-control/conduit_control --config ${home}/george-lab/conduit-control/seats.json";
  ccHome = "${home}/george-lab/conduit-control/home";
  mkSeat = id: wd: extra: {
    description = "conduit seat ${id}";
    wantedBy = [ "default.target" ];
    serviceConfig = {
      ExecStart = "${cc} --launch-exec ${id} ${ccHome}";
      WorkingDirectory = wd;
      Restart = "on-failure";
    } // extra;
  };
  py = "${pkgs.python3}/bin/python3";
  userSvc = desc: exec: wd: extra: {
    description = desc;
    wantedBy = [ "default.target" ];
    serviceConfig = { ExecStart = exec; Restart = "on-failure"; }
      // (lib.optionalAttrs (wd != null) { WorkingDirectory = wd; }) // extra;
  };
in {
  # The fleet's compiled legs (conduit_control, llama-server) are dynamically
  # linked binaries built for generic Linux; nix-ld is what lets them run on
  # NixOS at all. Found by the 2026-12-15 VM parity walk (stub-ld refusal).
  programs.nix-ld.enable = true;
  # The PC's llama.cpp build links Vulkan (GPU build; seats run it with
  # --n-gpu-layers 0 in CPU contexts, but the loader must exist to start).
  programs.nix-ld.libraries = [ pkgs.vulkan-loader ];

  # roam.py shells out to ffmpeg (Frigate clip work); on the PC it rides the
  # distro user env, so the image must carry it. Found by the same walk
  # (roam FileNotFoundError: 'ffmpeg').
  # llama-cpp: the seat runtime must come from the OS's own package set —
  # the PC's llama.cpp build is linked against glibc 2.43 (Arch rolling)
  # and cannot run on this base's glibc 2.40, nix-ld or not. The install
  # path points the conduit's state path (~/llama.cpp/build/bin) at this
  # build. Found by the same walk (GLIBC_2.43 not found).
  environment.systemPackages = [ pkgs.ffmpeg pkgs.llama-cpp ];

  systemd.user.services = {
    # --- seats (seat-cpp atom) ---
    george-14-cpp = mkSeat "george-14-cpp" "${home}/george-lab" {};
    llama-gemma = mkSeat "gemma-8080" "${home}/wave-sunday/harness"
      { Environment = "HSA_OVERRIDE_GFX_VERSION=10.3.0"; };
    llama-qwen3b = mkSeat "qwen3b-8081" "${home}/wave-sunday/harness"
      { Environment = "HSA_OVERRIDE_GFX_VERSION=10.3.0"; };
    llama-router = mkSeat "router-8090" "${home}/george-lab"
      { Environment = "HSA_OVERRIDE_GFX_VERSION=10.3.0"; };
    george-chat = mkSeat "george-chat-8091" "${home}/george-lab/sensor-ego-v3" {};
    # nomic-embed (:8094) is carried as a named delta: crash-looping tonight,
    # pre-existing fault left as found; the install path seats it from
    # george-lab's own unit file during re-provision.

    # --- wave-sunday (LIVE PRODUCTION — never disturbed by build work) ---
    dweller = userSvc "Dweller — resident wrapper for the wave harness"
      "${home}/wave-sunday/.venv/bin/python ${home}/wave-sunday/harness/dweller.py --live"
      "${home}/wave-sunday/harness" {} // { path = [ pkgs.ffmpeg ]; };
    relay = userSvc "Wave L2 relay (:8095)"
      "${home}/wave-sunday/.venv/bin/python -m uvicorn relay:app --host 127.0.0.1 --port 8095"
      "${home}/wave-sunday/relay"
      { Environment = [ "REASON_BASE_URL=http://127.0.0.1:8090" "REASON_MODEL=reason-30b" "CHAT_BASE_URL=http://127.0.0.1:8080" ]; } // { path = [ pkgs.ffmpeg ]; };

    # --- dashboard ---
    dashboard-serve = userSvc "AI Core flow dashboard (:8099)"
      "${py} ${home}/george-lab/dashboard/serve.py 8099" "${home}/george-lab/dashboard" {};

    # --- hermes: the OpenRouter leg, available at boot (boot requirement).
    # The key arrives via sops (EnvironmentFile), never from the image. ---
    hermes-gateway-sbx = userSvc "Hermes Agent Gateway (sbx sandbox)"
      "${home}/sbx-metal-stageB/run-hermes-gateway.sh" "${home}"
      { EnvironmentFile = "/run/secrets/openrouter-api-key.env"; };

    # --- sensor-ego v3 / loops ---
    mic-watch = userSvc "Mic hopper — hey George + emergency audio"
      "${home}/.hermes/hermes-agent/venv/bin/python ${home}/george-lab/sensor-ego-v3/mic_watch.py"
      "${home}/george-lab/sensor-ego-v3" {};
    # NixOS generates units with a restricted PATH (coreutils/grep/sed/
    # systemd only) — a unit that shells out must declare `path` or its
    # subprocesses 203/ENOENT at runtime. roam shells to ffmpeg.
    # (2026-12-15 parity walk.)
    roam = userSvc "Roaming observer — single live truth feed"
      "${py} ${home}/george-lab/loops/roam.py" "${home}/george-lab/loops" {}
      // { path = [ pkgs.ffmpeg ]; };
    sensor-ego-v3-dwell = userSvc "Sensor Ego dwell tick"
      "${py} ${home}/george-lab/sensor-ego-v3/dwell_tick.py" "${home}/george-lab/sensor-ego-v3" {};
    ai-mcp-dwell = userSvc "AI Core MCP (dwell) user bridge"
      "${py} /opt/ai-core/rings/atmosphere/mcp-dwell.py" null {};
  };

  # --- MCP rings (system services, loopback :9101-:9109) ---
  # Ring assignment verified against the live /opt/ai-core tree on the PC
  # (2026-12-15 parity walk): state={coding,memory},
  # actuation={files,shell}, atmosphere={dwell,sound,vision,voice,web}.
  # The first cut had files/sound/vision/voice on the wrong rings.
  systemd.services = lib.listToAttrs (map (s: lib.nameValuePair "ai-mcp-${s.name}" {
    description = "AI Core MCP (${s.name})";
    wantedBy = [ "multi-user.target" ];
    serviceConfig = {
      ExecStart = "${py} /opt/ai-core/rings/${s.ring}/mcp-${s.name}.py";
      User = "dezritawre";
      Restart = "on-failure";
    };
  }) [
    { name = "coding"; ring = "state"; } { name = "files"; ring = "actuation"; }
    { name = "memory"; ring = "state"; } { name = "shell"; ring = "actuation"; }
    { name = "sound"; ring = "atmosphere"; } { name = "vision"; ring = "atmosphere"; }
    { name = "voice"; ring = "atmosphere"; } { name = "web"; ring = "atmosphere"; }
  ]);

  # --- the timer fleet (cadences as captured / stated in the records) ---
  # The remaining ~25 user timers' unit files ride the home re-provision
  # verbatim; these are the ones whose cadence the records state outright.
  systemd.user.timers = {
    dashboard-collect = { wantedBy = [ "timers.target" ]; timerConfig = { OnUnitActiveSec = "30s"; }; };
    held-logic = { wantedBy = [ "timers.target" ]; timerConfig = { OnUnitActiveSec = "5min"; }; };
    ha-assumption-feed = { wantedBy = [ "timers.target" ]; timerConfig = { OnUnitActiveSec = "1min"; }; };
    sensor-ego-v3-dwell-t = { wantedBy = [ "timers.target" ]; timerConfig = { OnUnitActiveSec = "15min"; }; };
    hermes-backup = { wantedBy = [ "timers.target" ]; timerConfig = { OnCalendar = "*-*-* 02:00:00"; }; };
    sensor-ego-v3-subconscious = { wantedBy = [ "timers.target" ]; timerConfig = { OnCalendar = "*-*-* 03:30:00"; }; };
  };
}
