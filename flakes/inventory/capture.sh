#!/usr/bin/env bash
# Read-only inventory capture from the Omarchy PC (dezritawre@100.82.181.57).
# Redaction happens LOCALLY before anything is written to disk.
set -u
export TUNNEL_PROXY="${HTTPS_PROXY%:*}:3130"
pcssh() { ssh -i "$HOME/.ssh/id_ed25519" -o "ProxyCommand=$HOME/workspace/bin/tsproxy.py %h %p" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=20 dezritawre@100.82.181.57 "$@"; }
OUT="$HOME/workspace/ai-core-flakes/inventory"
mkdir -p "$OUT"

redact() {
  sed -E \
    -e 's|(rtsp://)[^/@[:space:]]+:[^/@[:space:]]+@|\1REDACTED@|g' \
    -e 's|((api[_-]?key\|apikey\|token\|secret\|password\|passwd\|credential)[^=:]*[=:])[[:space:]]*[^[:space:]",]+|\1 REDACTED|gi' \
    -e 's|sk-[A-Za-z0-9_-]{10,}|sk-REDACTED|g' \
    -e 's|(Bearer )[A-Za-z0-9._-]+|\1REDACTED|g'
}

run() { # run <file> <remote command>
  local f="$1"; shift
  echo "== capturing $f"
  pcssh "$1" 2>/dev/null | redact > "$OUT/$f"
  wc -l "$OUT/$f"
}

run 01-sessions.txt 'who; echo ---; loginctl list-sessions --no-legend; echo --- idle ---; loginctl show-session 2 -p IdleHint -p IdleSinceHint 2>/dev/null; echo --- top cpu ---; ps -eo pid,pcpu,pmem,comm --sort=-pcpu | head -15; echo --- mem ---; free -g; echo --- load ---; uptime'
run 02-units-system.txt 'systemctl list-units --type=service --no-legend --all | head -100; echo === ENABLED ===; systemctl list-unit-files --type=service --state=enabled --no-legend | head -80'
run 03-units-user.txt 'systemctl --user list-units --type=service --no-legend --all; echo === TIMERS ===; systemctl --user list-timers --no-legend --all; systemctl list-timers --no-legend --all | head -20; echo === ENABLED USER ===; systemctl --user list-unit-files --type=service --state=enabled --no-legend'
run 04-ports.txt 'ss -tlnp 2>/dev/null | head -60; echo === UDP ===; ss -ulnp 2>/dev/null | head -20'
run 05-docker.txt 'docker ps --format "{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null; echo === volumes ===; docker volume ls 2>/dev/null; echo === sbx ===; sbx ls 2>/dev/null || docker sandbox ls 2>/dev/null || echo "sbx list unavailable"'
run 06-storage.txt 'lsblk -o NAME,SIZE,TYPE,MOUNTPOINT,FSTYPE; echo === df ===; df -h / /mnt/storage /home 2>/dev/null; echo === /mnt/storage top ===; ls /mnt/storage; echo === home top ===; ls ~ | head -50; echo === home sizes ===; du -sh ~/wave-sunday ~/george-lab ~/iter13_bench 2>/dev/null'
run 07-tailscale.txt 'tailscale version; tailscale status 2>/dev/null | head -25; tailscale ip -4 2>/dev/null'
run 08-packages.txt 'pacman -Q | wc -l; pacman -Q | grep -iE "^(steam|obs-studio|brave|chromium|firefox|libreoffice|docker|podman|tailscale|openssh|pipewire|wireplumber|hyprland|go2rtc|frigate|immich|syncthing|wol|ethtool|llama|nodejs|python|rust|go |gcc|ffmpeg|vulkan|rocm|mesa)" | head -60; echo === flatpak ===; flatpak list 2>/dev/null | head -20'
run 09-frigate.txt 'find ~ /mnt/storage -maxdepth 4 -iname "config.yml" -path "*frigate*" 2>/dev/null; ls ~/frigate 2>/dev/null; ls /mnt/storage/frigate 2>/dev/null; F=$(find ~ -maxdepth 5 -iname "config.yml" -path "*frigate*" 2>/dev/null | head -1); echo "CONFIG: $F"; [ -n "$F" ] && grep -vE "^\s*#" "$F" | grep -vE "^\s*$" | head -120'
run 10-ha.txt 'find ~ /mnt/storage -maxdepth 4 -name "configuration.yaml" 2>/dev/null | head; H=$(find ~ -maxdepth 5 -name "configuration.yaml" 2>/dev/null | head -1); echo "HA CONFIG: $H"; [ -n "$H" ] && ls "$(dirname "$H")" && echo === && head -60 "$H"'
run 11-george.txt 'ls ~/george-lab; echo === seats ===; ls ~/george-lab/seats 2>/dev/null; ls ~/wave-sunday; echo === models ===; find ~/wave-sunday ~/george-lab -maxdepth 4 -iname "*.gguf" 2>/dev/null | head -20; echo === conduit ===; ls ~/george-lab/dashboard 2>/dev/null | head; cat ~/george-lab/dashboard/gate.json 2>/dev/null | head -20'
run 12-envnames.txt 'for f in ~/.config/hermes/*.env ~/.hermes/*.env ~/george-lab/.env ~/.env; do [ -f "$f" ] && echo "ENVFILE $f:" && cut -d= -f1 "$f" | grep -v "^#" | grep -v "^$"; done; echo === hermes dirs ===; ls ~/.config/hermes 2>/dev/null; ls ~/hermes 2>/dev/null; find ~ -maxdepth 3 -iname "*hermes*" 2>/dev/null | head'
run 13-cron.txt 'crontab -l 2>/dev/null | grep -v "^#" | grep -v "^$"; echo === ssh pub keys (names only) ===; ls ~/.ssh/; echo === authorized key comments ===; awk "{print \$NF}" ~/.ssh/authorized_keys 2>/dev/null'
run 14-desktop.txt 'echo $XDG_CURRENT_DESKTOP; ls ~/.config/hypr 2>/dev/null | head; pacman -Q | grep -iE "^(hyprland|quickshell|waybar|walker|mako|swayosd)" ; echo === autostart ===; ls ~/.config/autostart 2>/dev/null; ls /etc/xdg/autostart 2>/dev/null | head'
echo DONE
