{ config, pkgs, lib, ... }:
# The Muse door (test-link atom): test builds only. The service waits for
# network + Tailscale Running, verifies sshd is key-only, then serves the
# ready endpoint bound to the tailnet IPv4 ONLY (no wildcard path exists in
# the code). The toggle is a flag file the dashboard flips; Muse's first
# reach is what triggers Zak's per-address approval in the Muse app.
let
  door = pkgs.writeText "aicore-test-link-door.py" ''
    import json, subprocess, time, http.server, socket, os, sys
    FLAG = "/var/lib/aicore/test-link.enabled"
    def ts_ip():
        try:
            out = subprocess.run(["tailscale", "status", "--json"],
                                 capture_output=True, text=True, timeout=10).stdout
            d = json.loads(out)
            if d.get("BackendState") != "Running":
                return None
            ips = d.get("Self", {}).get("TailscaleIPs", [])
            return next((i for i in ips if "." in i), None)
        except Exception:
            return None
    def key_only():
        try:
            out = subprocess.run(["sshd", "-T"], capture_output=True, text=True, timeout=10).stdout
            return "passwordauthentication no" in out and "kbdinteractiveauthentication no" in out
        except Exception:
            return False
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({"ready": True, "door": "muse-test-link",
                               "key_only_sshd": key_only()}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a): pass
    while not os.path.exists(FLAG):
        time.sleep(5)
    ip = None
    while ip is None:
        ip = ts_ip()
        if ip is None: time.sleep(5)
    if not key_only():
        print("REFUSING to open the door: sshd is not key-only", flush=True)
        sys.exit(1)
    http.server.HTTPServer((ip, 8471), H).serve_forever()
  '';
  cli = pkgs.writeShellScriptBin "aicore-test-link" ''
    case "''${1:-status}" in
      enable)  mkdir -p /var/lib/aicore && touch /var/lib/aicore/test-link.enabled && echo "test-link: enabled" ;;
      disable) rm -f /var/lib/aicore/test-link.enabled && echo "test-link: disabled" ;;
      status)  [ -f /var/lib/aicore/test-link.enabled ] && echo "test-link: enabled" || echo "test-link: disabled";
               ip=$(tailscale ip -4 2>/dev/null || echo none); echo "tailnet ip: $ip";
               curl -s --max-time 3 "http://$ip:8471/" 2>/dev/null || echo "endpoint: not answering" ;;
      *) echo "usage: aicore-test-link [enable|disable|status]"; exit 1 ;;
    esac
  '';
in {
  environment.systemPackages = [ cli ];
  systemd.tmpfiles.rules = [ "d /var/lib/aicore 0755 root root -" ];
  systemd.services.aicore-test-link = {
    description = "Muse Test Link door (test builds only)";
    wantedBy = [ "multi-user.target" ];
    after = [ "network-online.target" "tailscaled.service" "sshd.service" ];
    wants = [ "network-online.target" ];
    serviceConfig = {
      ExecStart = "${pkgs.python3}/bin/python3 ${door}";
      Restart = "on-failure";
    };
  };
}
