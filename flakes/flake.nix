{
  description = "AI Core flake registry + composition. THE REGISTRY IS THE CONFIG: registry.nix is the list; this flake generates the base from it. Edit the list, regenerate, rebuild — never edit a running system.";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41";
    # No sops-nix input: its install-secrets tool fails to build against the
    # pinned nixpkgs' Go (go.mod wants >= 1.26, tree has 1.25.10 — graded
    # 2026-12-14). The secrets path is hand-rolled in modules/secrets.nix
    # (sops + age, agenix-class), which is also easier to see and repair.
  };

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      registry = import ./registry.nix;
      atomModule = name: import (./atoms + "/${name}/module.nix");
      atomModules = map (a: atomModule a.name) registry.atoms;
      plumbing = [
        ./modules/host.nix
        ./modules/desktop.nix
        ./modules/containers.nix
        ./modules/george.nix
        ./modules/secrets.nix
        ./modules/test-link.nix
        # The registry ships inside the system (the furniture property needs
        # the compositions reachable from the installed machine itself).
        { environment.etc."aicore/flakes".source = self; }
      ];
      mkSystem = extra: nixpkgs.lib.nixosSystem {
        inherit system;
        modules = atomModules ++ plumbing ++ extra;
      };
      taskNames = [ "task-limine-cmdline" "task-inspect" "task-health" "task-logs"
                    "task-restart-seat" "task-headroom" "task-update-check" "task-verify-source"
                    "task-layout" ];
      knowledgeNames = [ "sop-limine-cmdline" "sop-install-os" "sop-sudo-hands"
                         "explainer-registry" "explainer-secrets" "explainer-parity" ];
      mkTask = name: pkgs.runCommand name {} ''
        mkdir -p $out/bin
        install -m755 ${./. + "/atoms/${name}/task.sh"} $out/bin/${name}
      '';
      mkDoc = name: pkgs.runCommand name {} ''
        mkdir -p $out/bin
        printf '#!/bin/sh\nexec cat %s\n' "${./. + "/atoms/${name}/content.md"}" > $out/bin/${name}
        chmod +x $out/bin/${name}
      '';
    in {
      lib = {
        inherit registry;
        compositionModules = atomModules ++ plumbing;
        # Host modules exported so experiment compositions (other flakes) can
        # build on a host shape without absolute-path references.
        hostModules = { pc = ./hosts/pc.nix; vm = ./hosts/vm.nix; pc-sdb = ./hosts/pc-sdb.nix; };
      };

      # Task + knowledge flakes, activatable by name from the registry root:
      #   nix run .#task-health   /   nix run .#explainer-secrets
      apps.${system} =
        (nixpkgs.lib.genAttrs taskNames (n: { type = "app"; program = "${mkTask n}/bin/${n}"; }))
        // (nixpkgs.lib.genAttrs knowledgeNames (n: { type = "app"; program = "${mkDoc n}/bin/${n}"; }));

      nixosConfigurations = {
        # The PC: Omarchy's replacement, composed from the registry.
        # The base configurations carry the standard layout module — it is
        # the sole definer of the /etc/aicore/layout marker.
        pc = mkSystem [ ./hosts/pc.nix ./layouts/standard.nix ];
        # Named variant (2026-12-16): the PC composition on the extra SSD
        # (sdb) as system disk, dual-boot probation beside Omarchy — see
        # hosts/pc-sdb.nix. Same registry, named adjustments only.
        pc-sdb = mkSystem [ ./hosts/pc-sdb.nix ./layouts/standard.nix ];
        # The rig VM: same composition, qemu-shaped. Experiments attach here.
        vm = mkSystem [ ./hosts/vm.nix ./layouts/standard.nix ];
        # Layouts — saved compositions (first-class registry objects, see
        # layouts/layouts.json). Switching = activating the generation.
        pc-deep-work = mkSystem [ ./hosts/pc.nix ./layouts/deep-work.nix ];
        pc-party = mkSystem [ ./hosts/pc.nix ./layouts/party.nix ];
        pc-editing = mkSystem [ ./hosts/pc.nix ./layouts/editing.nix ];
        vm-deep-work = mkSystem [ ./hosts/vm.nix ./layouts/deep-work.nix ];
        vm-party = mkSystem [ ./hosts/vm.nix ./layouts/party.nix ];
        vm-editing = mkSystem [ ./hosts/vm.nix ./layouts/editing.nix ];
      };

      packages.${system} = {
        iso = (mkSystem [
          ./hosts/pc.nix
          ./layouts/standard.nix
          (nixpkgs + "/nixos/modules/installer/cd-dvd/installation-cd-minimal.nix")
          # nixpkgs 25.11 renamed isoImage.isoName -> image.fileName (the old
          # name is ignored with a warning; graded 2026-12-14 when the built
          # ISO kept the upstream default filename).
          { image.fileName = "aicore-flake-os-20261214.iso"; }
        ]).config.system.build.isoImage;
        # Installer image for the pc-sdb dual-boot variant: same live
        # environment shape, sdb host module, distinct filename so the two
        # install media can never be confused at the verify-source gate.
        iso-sdb = (mkSystem [
          ./hosts/pc-sdb.nix
          ./layouts/standard.nix
          (nixpkgs + "/nixos/modules/installer/cd-dvd/installation-cd-minimal.nix")
          { image.fileName = "aicore-flake-os-sdb-dualboot.iso"; }
        ]).config.system.build.isoImage;
        registry-check = pkgs.runCommand "registry-check" {} ''
          ${pkgs.python3}/bin/python3 ${./tools/check_registry.py} ${./.} | tee $out
        '';

        # The router as a drop-in CONTAINER (Zak's directive, 2026-12-16:
        # "make sure router container is ready to drop in"). Same routerd,
        # same tiers table, same registry corpus as the seated systemd
        # service in atoms/router/module.nix — packaged as an OCI image so
        # it can be loaded and run anywhere without a rebuild. Inside a
        # container there is no systemd user session to actuate, so the
        # image runs the proc backend (the grading backend); the seated
        # service on the OS keeps the systemd backend. The image carries
        # the systemctl client and runs the systemd backend: standalone,
        # its actuation calls honestly report the tiers inactive (there
        # is no host systemd to seat them — that is the seated service's
        # job on the OS), while the arbiter state and the executor lane
        # (index/grammar/web) run for real.
        router-image =
          let
            routerBundle = pkgs.runCommand "aicore-router-bundle" {} ''
              mkdir -p $out/libexec/aicore-router $out/etc/aicore/flakes $out/state
              cp ${./atoms/router/routerd.py} $out/libexec/aicore-router/routerd.py
              cp ${./atoms/router/tiers.json} $out/libexec/aicore-router/tiers.json
              cp ${./FLAKE-REGISTRY.md} $out/etc/aicore/flakes/FLAKE-REGISTRY.md
            '';
          in pkgs.dockerTools.buildLayeredImage {
            name = "aicore-router";
            tag = "20261216";
            contents = [ routerBundle pkgs.python3 pkgs.cacert pkgs.systemd ];
            config = {
              Cmd = [
                "${pkgs.python3}/bin/python3"
                "/libexec/aicore-router/routerd.py"
                "--tiers" "/libexec/aicore-router/tiers.json"
                "--backend" "systemd"
                "--port" "8077"
                "--events" "/state/events.jsonl"
                "--state-dir" "/state"
                "--corpus" "/etc/aicore/flakes/FLAKE-REGISTRY.md"
              ];
              ExposedPorts = { "8077/tcp" = {}; };
              WorkingDir = "/state";
              # routerd shells out to a bare `systemctl`; store bins are
              # not on a dockerTools image's default PATH, so name them.
              Env = [ "PATH=${pkgs.systemd}/bin:${pkgs.python3}/bin:/usr/bin:/bin"
                      "SSL_CERT_FILE=${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt" ];
            };
          };
      };

      checks.${system} = {
        pc-evaluates = pkgs.writeText "pc-evaluates"
          self.nixosConfigurations.pc.config.system.build.toplevel.drvPath;
        vm-evaluates = pkgs.writeText "vm-evaluates"
          self.nixosConfigurations.vm.config.system.build.toplevel.drvPath;
        pc-sdb-evaluates = pkgs.writeText "pc-sdb-evaluates"
          self.nixosConfigurations.pc-sdb.config.system.build.toplevel.drvPath;
      };
    };
}
