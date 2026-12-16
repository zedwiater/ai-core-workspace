{ config, pkgs, lib, ... }:
# The captured OCI stacks, at tonight's image tags, for function parity.
# All /srv/aicore/* paths are root-disk state: re-provisioned by the install
# path (INSTALL.md). Media/library paths on /mnt/storage persist by placement.
# Layouts (the furniture property) choose which stacks are in the room via
# aicore.activeContainers; the standard layout keeps them all.
let
  allContainers = {

    frigate = {
      image = "ghcr.io/blakeblackshear/frigate:0.18.3"; # tonight's PC tag (AIOS image line pins 0.18.4 — named difference)
      volumes = [
        "/srv/aicore/frigate/config:/config"        # config.yml re-provisioned (shape: inventory/09)
        "/srv/aicore/frigate/recordings:/tmp/cache"
        "/mnt/storage/frigate:/media/frigate"       # persists by placement
      ];
      ports = [ "8971:8971" "8082:5000" "8083:8080" "8556:8555" ];
      environmentFiles = [ "/run/secrets/frigate-env" ]; # RTSP creds, provisioned at boot
      extraOptions = [ "--shm-size=256m" "--network=aicore-net" ];
    };
    frigate-mosquitto = {
      image = "eclipse-mosquitto:2";
      volumes = [ "/srv/aicore/mosquitto:/mosquitto" ];
      ports = [ "127.0.0.1:1883:1883" ];
      extraOptions = [ "--network=aicore-net" ];
    };

    immich-server = {
      image = "ghcr.io/immich-app/immich-server:v3.4.2";
      volumes = [ "/mnt/storage/immich:/usr/src/app/upload" ]; # library persists by placement
      ports = [ "2283:2283" ];
      environment = { DB_HOSTNAME = "immich-postgres"; REDIS_HOSTNAME = "immich-redis"; };
      environmentFiles = [ "/run/secrets/immich-env" ];
      dependsOn = [ "immich-postgres" "immich-redis" "immich-machine-learning" ];
      extraOptions = [ "--network=aicore-net" ];
    };
    immich-machine-learning = {
      image = "ghcr.io/immich-app/immich-machine-learning:v3.4.2";
      volumes = [ "/srv/aicore/immich/ml-cache:/cache" ];
      extraOptions = [ "--network=aicore-net" ];
    };
    immich-postgres = {
      image = "ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0";
      volumes = [ "/srv/aicore/immich/postgres:/var/lib/postgresql/data" ]; # re-provisioned (volume export)
      environmentFiles = [ "/run/secrets/immich-env" ];
      extraOptions = [ "--network=aicore-net" ];
    };
    immich-redis = { image = "valkey/valkey:9"; extraOptions = [ "--network=aicore-net" ]; };

    homeassistant = {
      image = "ghcr.io/home-assistant/home-assistant:stable";
      volumes = [ "/srv/aicore/homeassistant:/config" ]; # config + state DB re-provisioned
      environment = { TZ = "America/New_York"; };
      extraOptions = [ "--network=host" ]; # tonight: host networking
    };

    music-assistant = {
      image = "ghcr.io/music-assistant/server:latest";
      volumes = [ "/srv/aicore/music-assistant:/data" ];
      extraOptions = [ "--network=host" ];
    };
  };
in {
  options.aicore.activeContainers = lib.mkOption {
    type = lib.types.listOf lib.types.str;
    default = lib.attrNames allContainers;
    description = "Which OCI stacks this layout seats (the furniture property).";
  };

  config.virtualisation.oci-containers.containers =
    lib.filterAttrs (n: _: lib.elem n config.aicore.activeContainers) allContainers;

  # Inter-container DNS: docker's embedded resolver only serves names on
  # user-defined networks, never on the default bridge — so the stacks that
  # address each other by name (immich-server -> immich-postgres/-redis,
  # frigate -> frigate-mosquitto) share `aicore-net`. Without it immich-server
  # dies on EAI_AGAIN and frigate cannot reach MQTT. Found by the 2026-12-15
  # VM parity walk; the first tree carried no network at all.
  config.systemd.services.aicore-container-network = {
    description = "Create the shared aicore-net docker network";
    wantedBy = [ "multi-user.target" ];
    after = [ "docker.service" ];
    requires = [ "docker.service" ];
    serviceConfig = {
      Type = "oneshot";
      RemainAfterExit = true;
      # NB: referenced via the system profile path, not ${pkgs.docker} —
      # interpolating the package here trips nixpkgs' insecure-package gate
      # on docker-28.5.2 in this channel.
      ExecStart = "/run/current-system/sw/bin/docker network inspect aicore-net";
      ExecStartPre = "-/run/current-system/sw/bin/docker network create aicore-net";
    };
  };
  config.systemd.services.docker-frigate.after = [ "aicore-container-network.service" ];
  config.systemd.services.docker-frigate-mosquitto.after = [ "aicore-container-network.service" ];
  config.systemd.services.docker-immich-server.after = [ "aicore-container-network.service" ];
  config.systemd.services.docker-immich-postgres.after = [ "aicore-container-network.service" ];
  config.systemd.services.docker-immich-redis.after = [ "aicore-container-network.service" ];
  config.systemd.services.docker-immich-machine-learning.after = [ "aicore-container-network.service" ];

  # State roots exist before first boot; contents arrive via the install path.
  config.systemd.tmpfiles.rules = [
    "d /srv/aicore/frigate/config 0755 root root -"
    "d /srv/aicore/frigate/recordings 0755 root root -"
    "d /srv/aicore/mosquitto 0755 root root -"
    "d /srv/aicore/immich/ml-cache 0755 root root -"
    "d /srv/aicore/immich/postgres 0755 root root -"
    "d /srv/aicore/homeassistant 0755 dezritawre users -"
    "d /srv/aicore/music-assistant 0755 root root -"
  ];
}
