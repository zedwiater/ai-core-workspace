#!/bin/sh
# install-layer.sh — install the base-agnostic AI Core baked-in layer.
# Arch-track copy (the Debian track's twin lives in the debian trees;
# same shapes, Arch specifics: /usr/bin/nologin, pacman auto-update
# units added). Namespaced: units aicore-*, user/group aicore, state
# /var/lib/aicore. It touches nothing outside the aicore namespace.
set -eu
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
# system user/group (the OS-design principal, spec SS1)
getent group aicore >/dev/null || groupadd --system aicore
id aicore >/dev/null 2>&1 || useradd --system --gid aicore --home-dir /var/lib/aicore --shell /usr/bin/nologin aicore
# The aicore service user operates this node's local devices
# (camera snapshots, mic capture): /dev/video* is root:video
# 660 and /dev/snd/* is root:audio 660, so aicore must sit in
# both groups or every device action dies with Permission
# denied while the same action works for the desktop user
# (browsermode6 rig finding, 2026-12-11).
usermod -aG video,audio aicore
install -d -o root -g aicore -m 2775 /var/lib/aicore
# SSH posture: key-only (browsermode5 item 1 shape; the battery
# check_ssh_door grades this file). Without it sshd keeps the
# Arch default PasswordAuthentication yes, which with any
# shipped console credential is a remote-login flaw, not a
# posture choice (rev4 security pass, 2026-12-11).
install -d /etc/ssh/sshd_config.d
printf '%s\n' '# AI Core SSH posture: key-only.' \
  'PasswordAuthentication no' \
  'KbdInteractiveAuthentication no' \
  'PubkeyAuthentication yes' \
  'PermitRootLogin prohibit-password' \
  > /etc/ssh/sshd_config.d/60-aicore.conf
chmod 644 /etc/ssh/sshd_config.d/60-aicore.conf
install -d /usr/libexec/aicore /etc/aicore /usr/share/aicore
install -m755 "$SRC/libexec/floor.py" /usr/libexec/aicore/floor.py
install -m755 "$SRC/libexec/dashboard.py" /usr/libexec/aicore/dashboard.py
install -m755 "$SRC/libexec/census.py" /usr/libexec/aicore/census.py
install -m755 "$SRC/libexec/greeter.sh" /usr/libexec/aicore/greeter.sh
install -m755 "$SRC/libexec/headroom.py" /usr/libexec/aicore/headroom.py
install -m755 "$SRC/libexec/first-boot-test.py" /usr/libexec/aicore/first-boot-test.py
install -m755 "$SRC/libexec/kernel-update-state.py" /usr/libexec/aicore/kernel-update-state.py
install -m755 "$SRC/libexec/collect-image.py" /usr/libexec/aicore/collect-image.py
install -m755 "$SRC/libexec/local-control.py" /usr/libexec/aicore/local-control.py
install -m755 "$SRC/libexec/audio-diag.py" /usr/libexec/aicore/audio-diag.py
install -m755 "$SRC/libexec/index.py" /usr/libexec/aicore/index.py
# browsermode6 libexec, Arch forms: conformance (shared by
# greeter + battery), live loops, the offline STT helper +
# transcription worker (D1/D3), the Frigate config/run pair
# and the HA run script (podman forms — this base has no
# docker daemon and its Python is 3.14, see ha-run.sh), and
# the install-stage model netpuller.
install -m755 "$SRC/libexec/conformance.py" /usr/libexec/aicore/conformance.py
install -m755 "$SRC/libexec/live-loops.py" /usr/libexec/aicore/live-loops.py
install -m755 "$SRC/libexec/stt.py" /usr/libexec/aicore/stt.py
install -m755 "$SRC/libexec/transcribe-worker.py" /usr/libexec/aicore/transcribe-worker.py
install -m755 "$SRC/libexec/frigate-config.py" /usr/libexec/aicore/frigate-config.py
install -m755 "$SRC/libexec/frigate-run.sh" /usr/libexec/aicore/frigate-run.sh
install -m755 "$SRC/libexec/ha-run.sh" /usr/libexec/aicore/ha-run.sh
install -m755 "$SRC/libexec/model-netpull.py" /usr/libexec/aicore/model-netpull.py
# kernel-reboot design (Zak, 2026-12-11): the announcer + the
# window check behind the owner-chosen reboot window.
install -m755 "$SRC/libexec/reboot-announce.py" /usr/libexec/aicore/reboot-announce.py
install -m755 "$SRC/libexec/reboot-window.sh" /usr/libexec/aicore/reboot-window.sh
# Muse Test Link (the owner's ruling, 2026-12-11): the
# testing-only door — same shape as the Debian track.
# test-link.py is the toggle record + the service body; the
# build flavor stamp decides whether the door exists at
# all (test builds: yes, toggle default ON; production:
# absent, service inert). CLI: /usr/local/bin/aicore-test-link.
install -m755 "$SRC/libexec/test-link.py" /usr/libexec/aicore/test-link.py
cat > /usr/local/bin/aicore-test-link <<'TLEOF'
#!/bin/sh
# aicore-test-link — the "Testing with Muse" toggle:
# on | off | status | ensure. The record lives in
# /var/lib/aicore/test-link.json; on a production build
# the door does not exist and `on` refuses on its face.
exec /usr/bin/python3 /usr/libexec/aicore/test-link.py "$@"
TLEOF
chmod 755 /usr/local/bin/aicore-test-link
# Goose harness leg (the swap-in build, 2026-12-12; GLOSSARY
# term "Goose"): same shape as the Debian track — Goose is
# the conversation/model-adapter leg behind the dashboard's
# Ask surface, running as a dedicated user with a root-owned
# locked config; its ONLY tool surface is the aicore bridge
# (typed actions over floor.py + planner state, writes held
# by the mediator for a one-shot dashboard approval). The
# binaries are staged payload (stage-payload.sh pins; NOT
# in git), placed by build.sh under /usr/lib/aicore/goose/.
# Absent payload is a NAMED gap, never silent.
install -m755 "$SRC/libexec/aicore-goose-bridge.py" /usr/libexec/aicore/aicore-goose-bridge.py
getent group aicore-goose >/dev/null || groupadd --system aicore-goose
id aicore-goose >/dev/null 2>&1 || useradd --system --gid aicore-goose --home-dir /var/lib/aicore/goose/data --shell /usr/bin/nologin aicore-goose
usermod -aG aicore-goose aicore
# GOOSE_DIR itself is aicore-owned: the mediator (user aicore)
# appends bridge-sessions.jsonl + proposals.jsonl directly in
# it (root-owned 0755 silently starved those writes — found in
# the first Debian rig grade, 2026-12-12). config/ stays
# root-owned (rendered, read-only to the goose user); data/
# is goose's.
install -d -o aicore -g aicore-goose -m 2775 /var/lib/aicore/goose
install -d -o root -g aicore-goose -m 0755 /var/lib/aicore/goose/config
install -d -o aicore-goose -g aicore-goose -m 0755 /var/lib/aicore/goose/data
install -o aicore -g aicore-goose -m 0664 /dev/null /var/lib/aicore/goose/bridge-sessions.jsonl
install -o aicore -g aicore-goose -m 0664 /dev/null /var/lib/aicore/goose/proposals.jsonl
# the bridge socket's runtime dir, group aicore-goose so the
# goose-side shim can traverse it (/run/aicore is aicore-only).
printf 'd /run/aicore-goose-bridge 2770 root aicore-goose - -\n' \
  > /usr/lib/tmpfiles.d/aicore-goose.conf
systemd-tmpfiles --create /usr/lib/tmpfiles.d/aicore-goose.conf >/dev/null 2>&1 || true
if [ -f /usr/lib/aicore/goose/goose ] && [ -f /usr/lib/aicore/goose/goose-acp ]; then
  chmod 755 /usr/lib/aicore/goose/goose /usr/lib/aicore/goose/goose-acp
  GOOSE_HASH_OK=1
  for pair in "goose 19b040d3e302afc97141b3fb71c22d0f6c79316bf818e18eb408e156cfa6a5ae" \
              "goose-acp 99f21597450f5fe51f1f2f91324a78c2a05d699c51215379580ed879a673d4f0"; do
    set -- $pair
    echo "$2  /usr/lib/aicore/goose/$1" | sha256sum -c - >/dev/null 2>&1 || GOOSE_HASH_OK=0
  done
  if [ "$GOOSE_HASH_OK" = 1 ]; then
    /usr/bin/python3 /usr/libexec/aicore/aicore-goose-bridge.py render-config /var/lib/aicore/goose/config/goose
    echo "GOOSE_SEATED binaries=verified config=rendered"
  else
    echo "GOOSE_PAYLOAD_HASH_MISMATCH — harness leg NOT seated (named gap)"
  fi
else
  echo "GOOSE_PAYLOAD_ABSENT — harness leg NOT seated (named gap; stage the pinned binaries per stage-payload.sh)"
fi
install -m644 "$SRC/systemd/aicore-goose.socket" /etc/systemd/system/aicore-goose.socket
install -m644 "$SRC/systemd/aicore-goose@.service" "/etc/systemd/system/aicore-goose@.service"
install -m644 "$SRC/systemd/aicore-goose-bridge.service" /etc/systemd/system/aicore-goose-bridge.service
# The .cpp conduit seat wrapper (D4): probe the seat table.
cat > /usr/local/bin/aicore-seat-cpp <<'CPPEOF'
#!/bin/sh
# aicore-seat-cpp — probe this node's .cpp seat table
# (read-only; the seat itself is started by
# aicore-cpp-seat.service through conduit_control --launch-exec).
exec /usr/share/aicore/cpp-seats/conduit_control \
  --config /var/lib/aicore/cpp-seats/seats.json "$@"
CPPEOF
chmod 755 /usr/local/bin/aicore-seat-cpp
install -m755 "$SRC/libexec/aicore-adjust" /usr/local/bin/aicore-adjust
# the real dashboard UI (dashboard.py serves it from here)
rm -rf /usr/share/aicore/dashboard-ui
cp -r "$SRC/dashboard-ui" /usr/share/aicore/dashboard-ui
# desktop entries: Herdr + Install discoverability on the desktop
install -d /usr/share/applications
install -m644 "$SRC/applications/aicore-herdr.desktop" /usr/share/applications/aicore-herdr.desktop
install -m644 "$SRC/applications/aicore-install.desktop" /usr/share/applications/aicore-install.desktop
install -m755 "$SRC/libexec/autoupdate.sh" /usr/libexec/aicore/autoupdate.sh
install -m755 "$SRC/libexec/aicore-seat" /usr/local/bin/aicore-seat
install -m755 "$SRC/libexec/payload-select.sh" /usr/libexec/aicore/payload-select.sh
for u in aicore-greeter aicore-census aicore-floor aicore-dashboard aicore-firstboot aicore-seat aicore-kernel-update-state aicore-autoupdate aicore-control aicore-live-loops aicore-transcribe aicore-cpp-seat aicore-frigate aicore-ha aicore-reboot-announce aicore-reboot-window aicore-testlink; do
  install -m644 "$SRC/systemd/$u.service" "/etc/systemd/system/$u.service"
done
for t in aicore-kernel-update-state aicore-autoupdate aicore-reboot-announce aicore-reboot-window; do
  install -m644 "$SRC/systemd/$t.timer" "/etc/systemd/system/$t.timer"
done
install -m644 "$SRC/polkit/49-aicore.rules" /etc/polkit-1/rules.d/49-aicore.rules
install -m440 "$SRC/sudoers/aicore" /etc/sudoers.d/aicore
install -m644 "$SRC/etc-aicore/payload-mode.conf" /etc/aicore/payload-mode.conf
install -m644 "$SRC/etc-aicore/build-flavor.conf" /etc/aicore/build-flavor.conf
# the shipped default window; aicore-install overwrites this
# file in the target with the owner's install-time choice.
install -m644 "$SRC/etc-aicore/update-window.conf" /etc/aicore/update-window.conf
install -m644 "$SRC/etc-aicore/expectations-template.md" /etc/aicore/expectations-template.md
if [ -d "$SRC/harness-image" ]; then
  rm -rf /usr/share/aicore/harness-image
  cp -r "$SRC/harness-image" /usr/share/aicore/harness-image
fi
install -m644 "$SRC/etc-aicore/gpu-paths.json" /etc/aicore/gpu-paths.json
# D2 UCM profile (authored on the Debian track, alsa data is
# base-agnostic): the sof-rt5682 card profile alsa-ucm-conf
# does not ship; install it where alsa-lib looks.
if [ -d /usr/share/aicore/ucm/sof-rt5682 ]; then
  install -d /usr/share/alsa/ucm2/Intel/sof-rt5682 /usr/share/alsa/ucm2/conf.d/sof-rt5682
  cp /usr/share/aicore/ucm/sof-rt5682/*.conf /usr/share/alsa/ucm2/Intel/sof-rt5682/
  ln -sf ../../Intel/sof-rt5682/sof-rt5682.conf /usr/share/alsa/ucm2/conf.d/sof-rt5682/sof-rt5682.conf
fi
if [ -d "$SRC/guidance-corpus" ]; then
  rm -rf /usr/share/aicore/guidance-corpus
  cp -r "$SRC/guidance-corpus" /usr/share/aicore/guidance-corpus
fi
# bundled payload artifact (small real artifact: the floor scripts)
install -d /usr/share/aicore/payload
tar -czf /usr/share/aicore/payload/floor-scripts.tar.gz -C "$SRC/libexec" floor.py dashboard.py greeter.sh
( cd /usr/share/aicore/payload && sha256sum floor-scripts.tar.gz > payload-manifest.sha256 )
systemctl daemon-reload 2>/dev/null || true
echo "LAYER_INSTALL_OK user=aicore corpus=$(ls /usr/share/aicore/guidance-corpus 2>/dev/null | wc -l)"
