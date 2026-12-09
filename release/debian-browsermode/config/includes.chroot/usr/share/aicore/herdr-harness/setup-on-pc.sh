#!/usr/bin/env bash
# setup-on-pc.sh — install the AI Core harness on THIS PC.
#
# PLAIN: user-level only, no sudo anywhere. The PC is the canonical
# machine, so this differs from the laptop setup in exactly the ways
# that follow from that: the Herdr binary is the PC's own /usr/bin/herdr
# (the pin itself — verified by hash, not copied), the house Herdr
# config already lives here (verified, untouched), the registry and
# the gate are read live from ~/george-lab/dashboard (never copied),
# and the CLI segment installs from this PC's own worktree
# (~/ai-core-cli-wt) into ~/aicore-cli, after which the greeter runs so
# the state is this PC's own measured state. Then the loopback web
# dashboard starts and the Herdr window builds. Idempotent.
# Run from the harness tree:  bash ~/aicore-harness/setup-on-pc.sh
set -uo pipefail

HHOME="${AICORE_HARNESS_HOME:-$HOME/aicore-harness}"
CLIPREFIX="$HOME/aicore-cli"
CLISRC="$HOME/ai-core-cli-wt"
export AI_CORE_CLI_PREFIX="$CLIPREFIX"
HERDR_PIN="0523d5773df6452b8e990134d5cc48105f9e6176329567633ab8aefc32ad79b8"

echo "== 1. Herdr binary (the PC's own /usr/bin/herdr is the pin) =="
if [ -x /usr/bin/herdr ] && \
   [ "$(sha256sum /usr/bin/herdr | cut -d' ' -f1)" = "$HERDR_PIN" ]; then
  echo "/usr/bin/herdr matches the pinned sha256 - using it as-is."
elif [ -x "$HHOME/payload/herdr" ]; then
  mkdir -p "$HOME/.local/bin"
  install -m 0755 "$HHOME/payload/herdr" "$HOME/.local/bin/herdr"
  echo "installed payload copy to ~/.local/bin/herdr"
  sha256sum "$HOME/.local/bin/herdr"
else
  echo "NO pinned herdr available (/usr/bin/herdr mismatch, no payload copy)" >&2
  exit 1
fi
herdr --version || /usr/bin/herdr --version

echo "== 2. Herdr house config (already this PC's own - verify only) =="
if [ -f "$HOME/.config/herdr/config.toml" ]; then
  sha256sum "$HOME/.config/herdr/config.toml"
  echo "left untouched - it is the source the other machines copy."
else
  mkdir -p "$HOME/.config/herdr"
  install -m 0644 "$HHOME/payload/herdr-config.toml" "$HOME/.config/herdr/config.toml"
  echo "no config existed - installed the payload copy."
fi

echo "== 3. Doors on PATH =="
mkdir -p "$HOME/.local/bin"
install -m 0755 "$HHOME/aicore-explain" "$HOME/.local/bin/aicore-explain"
install -m 0755 "$HHOME/aicore-herdr" "$HOME/.local/bin/aicore-herdr"
cat > "$HOME/.local/bin/aicore-floor" <<'WRAP'
#!/usr/bin/env bash
# aicore-floor — the script floor door, with this machine's prefix set.
export AI_CORE_CLI_PREFIX="${AI_CORE_CLI_PREFIX:-$HOME/aicore-cli}"
exec python3 "$AI_CORE_CLI_PREFIX/cli/floor_runner.py" "$@"
WRAP
chmod +x "$HOME/.local/bin/aicore-floor"

echo "== 4. CLI segment install (user prefix, no systemd) =="
bash "$CLISRC/release/cli/install-cli.sh" --prefix "$CLIPREFIX" --no-systemd

echo "== 5. Greeter — census + survey + index on this PC =="
python3 "$CLIPREFIX/cli/greeter.py" || echo "GREETER rc=$? (state may be partial)"

echo "== 6. Web dashboard bind: loopback only (this deploy copy) =="
sed -i 's/ThreadingHTTPServer(("0.0.0.0", PORT), H)/ThreadingHTTPServer(("127.0.0.1", PORT), H)/' \
  "$CLIPREFIX/cli/dashboard_headless.py"
grep -n "ThreadingHTTPServer" "$CLIPREFIX/cli/dashboard_headless.py"

echo "== 7. Web dashboard start (127.0.0.1:8100) =="
if curl -s -o /dev/null --max-time 3 http://127.0.0.1:8100/api/status; then
  echo "already answering"
else
  setsid nohup python3 "$CLIPREFIX/cli/dashboard_headless.py" \
    >"$CLIPREFIX/webui.log" 2>&1 &
  for _ in $(seq 1 20); do
    curl -s -o /dev/null --max-time 2 http://127.0.0.1:8100/api/status && break
    sleep 0.5
  done
fi
curl -s --max-time 3 http://127.0.0.1:8100/api/status || echo "WEBUI NOT ANSWERING"
echo

echo "== 8. Herdr window =="
"$HOME/.local/bin/aicore-herdr"

echo "== setup done =="
