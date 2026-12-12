#!/bin/sh
# install-layer.sh — install the base-agnostic AI Core baked-in layer.
# Same script on both tracks (Arch track calls it from its installer hooks;
# Debian track calls it from a live-build chroot hook and, for the LAB proof,
# directly in the guest). Namespaced: units aicore-*, user/group aicore,
# state /var/lib/aicore. It touches nothing outside the aicore namespace.
set -eu
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
# system user/group (the OS-design principal, spec SS1)
getent group aicore >/dev/null || groupadd --system aicore
id aicore >/dev/null 2>&1 || useradd --system --gid aicore --home-dir /var/lib/aicore --shell /usr/sbin/nologin aicore
# The aicore service user operates this node's local devices
# (camera snapshots, mic capture): /dev/video* is root:video
# 660 and /dev/snd/* is root:audio 660, so aicore must sit in
# both groups or every device action dies with Permission
# denied while the same action works for the desktop user
# (browsermode6 rig finding, 2026-12-11: fswebcam as aicore
# on the node's real camera).
usermod -aG video,audio aicore
# State dir (browsermode5, BM4 fix item 3): root:aicore, mode
# 2775 — setgid so every file created here lands in group
# aicore, group-writable so the DESKTOP user (seated in the
# aicore group by aicore-autologin / the greeter) can write the
# state the adjustment tools exist to adjust. BM4 shipped this
# root-owned and aicore-adjust crashed for the desktop user.
install -d -o root -g aicore -m 2775 /var/lib/aicore
# The live user joins the aicore group by name at bake-in (the
# account itself is created by live-config at boot; group
# membership by name resolves then). Installed users are added
# by aicore-autologin.service before their first session.
if getent group aicore | grep -q "aicore:"; then
  grep -q "^aicore:.*\buser\b" /etc/group ||
    sed -i '/^aicore:/ s/$/,user/' /etc/group || true
fi
install -d /usr/libexec/aicore /etc/aicore /usr/share/aicore
install -m755 "$SRC/libexec/floor.py" /usr/libexec/aicore/floor.py
install -m755 "$SRC/libexec/dashboard.py" /usr/libexec/aicore/dashboard.py
install -m755 "$SRC/libexec/census.py" /usr/libexec/aicore/census.py
install -m755 "$SRC/libexec/greeter.sh" /usr/libexec/aicore/greeter.sh
install -m755 "$SRC/libexec/headroom.py" /usr/libexec/aicore/headroom.py
install -m755 "$SRC/libexec/first-boot-test.py" /usr/libexec/aicore/first-boot-test.py
install -m755 "$SRC/libexec/kernel-update-state.py" /usr/libexec/aicore/kernel-update-state.py
install -m755 "$SRC/libexec/collect-image.py" /usr/libexec/aicore/collect-image.py
install -m755 "$SRC/libexec/index.py" /usr/libexec/aicore/index.py
install -m755 "$SRC/libexec/audio-diag.py" /usr/libexec/aicore/audio-diag.py
install -m755 "$SRC/libexec/live-loops.py" /usr/libexec/aicore/live-loops.py
install -m755 "$SRC/libexec/local-control.py" /usr/libexec/aicore/local-control.py
install -m755 "$SRC/libexec/autologin-setup.sh" /usr/libexec/aicore/autologin-setup.sh
# browsermode6 libexec: conformance (shared by greeter +
# battery), the offline STT helper + transcription worker
# (D1/D3), and the Frigate config/run pair (expansion spec).
install -m755 "$SRC/libexec/conformance.py" /usr/libexec/aicore/conformance.py
install -m755 "$SRC/libexec/stt.py" /usr/libexec/aicore/stt.py
install -m755 "$SRC/libexec/transcribe-worker.py" /usr/libexec/aicore/transcribe-worker.py
install -m755 "$SRC/libexec/frigate-config.py" /usr/libexec/aicore/frigate-config.py
install -m755 "$SRC/libexec/frigate-run.sh" /usr/libexec/aicore/frigate-run.sh
# bm6 security respin (D-3): the reboot window + its
# announcer. update-window.py renders the owner's window
# into the unattended-upgrades config; reboot-announcer.py
# warns 2 hours ahead (delta + dashboard + toast + the
# floor's `reboot` answer); aicore-reboot-care.timer drives
# both. The CLI door is /usr/local/bin/aicore-update-window.
install -m755 "$SRC/libexec/update-window.py" /usr/libexec/aicore/update-window.py
install -m755 "$SRC/libexec/reboot-announcer.py" /usr/libexec/aicore/reboot-announcer.py
cat > /usr/local/bin/aicore-update-window <<'EOF'
#!/bin/sh
# aicore-update-window — show / set this machine's kernel
# reboot window (D-3). The record lives in
# /var/lib/aicore/update-window.json; rendering into
# /etc/apt needs root and otherwise happens within
# 15 minutes via aicore-reboot-care.timer.
exec /usr/bin/python3 /usr/libexec/aicore/update-window.py "$@"
EOF
chmod 755 /usr/local/bin/aicore-update-window
# Muse Test Link (the owner's ruling, 2026-12-11): the
# testing-only door. test-link.py is the greeter toggle
# record + the service body; the build flavor stamp decides
# whether the door exists at all (test builds: yes, toggle
# default ON; production builds: absent, service inert).
# The CLI door is /usr/local/bin/aicore-test-link.
install -m755 "$SRC/libexec/test-link.py" /usr/libexec/aicore/test-link.py
cat > /usr/local/bin/aicore-test-link <<'EOF'
#!/bin/sh
# aicore-test-link — the "Testing with Muse" toggle:
# on | off | status | ensure. The record lives in
# /var/lib/aicore/test-link.json; on a production build
# the door does not exist and `on` refuses on its face.
exec /usr/bin/python3 /usr/libexec/aicore/test-link.py "$@"
EOF
chmod 755 /usr/local/bin/aicore-test-link
# Goose harness leg (the swap-in build, 2026-12-12; GLOSSARY
# term "Goose", BUILD-PLAN in the build record): Goose is the
# conversation/model-adapter leg behind the dashboard's Ask
# surface — nothing more. It runs as a dedicated user with a
# root-owned locked config; its ONLY tool surface is the
# aicore bridge (aicore-goose-bridge.py: a closed manifest of
# typed actions over floor.py + planner state, writes held
# by the mediator for a one-shot dashboard approval). The
# binaries are staged payload (PAYLOAD.md pins; NOT in git),
# placed by the build under /usr/lib/aicore/goose/ in the
# image. Absent payload is a NAMED gap, never silent.
install -m755 "$SRC/libexec/aicore-goose-bridge.py" /usr/libexec/aicore/aicore-goose-bridge.py
getent group aicore-goose >/dev/null || groupadd --system aicore-goose
id aicore-goose >/dev/null 2>&1 || useradd --system --gid aicore-goose --home-dir /var/lib/aicore/goose/data --shell /usr/sbin/nologin aicore-goose
# the mediator (user aicore) chgrps its bridge socket to
# aicore-goose so the goose-side shim can connect.
usermod -aG aicore-goose aicore
# GOOSE_DIR itself is aicore-owned: the mediator (user aicore)
# appends bridge-sessions.jsonl + proposals.jsonl directly in
# it (root-owned 0755 silently starved those writes — found in
# the first rig grade, 2026-12-12). config/ stays root-owned
# (rendered, read-only to the goose user); data/ is goose's.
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
  echo "GOOSE_PAYLOAD_ABSENT — harness leg NOT seated (named gap; stage the pinned binaries per PAYLOAD.md)"
fi
install -m644 "$SRC/systemd/aicore-goose.socket" /etc/systemd/system/aicore-goose.socket
install -m644 "$SRC/systemd/aicore-goose@.service" "/etc/systemd/system/aicore-goose@.service"
install -m644 "$SRC/systemd/aicore-goose-bridge.service" /etc/systemd/system/aicore-goose-bridge.service
# The .cpp conduit seat wrapper (D4): probe the seat table.
cat > /usr/local/bin/aicore-seat-cpp <<'EOF'
#!/bin/sh
# aicore-seat-cpp — probe this node's .cpp seat table
# (read-only; the seat itself is started by
# aicore-cpp-seat.service through conduit_control --launch-exec).
exec /usr/share/aicore/cpp-seats/conduit_control \
  --config /var/lib/aicore/cpp-seats/seats.json "$@"
EOF
chmod 755 /usr/local/bin/aicore-seat-cpp
install -m755 "$SRC/libexec/aicore-adjust" /usr/local/bin/aicore-adjust
install -m755 "$SRC/libexec/aicore-seat" /usr/local/bin/aicore-seat
install -m755 "$SRC/libexec/payload-select.sh" /usr/libexec/aicore/payload-select.sh
install -m755 "$SRC/libexec/model-netpull.py" /usr/libexec/aicore/model-netpull.py
for u in aicore-greeter aicore-census aicore-floor aicore-dashboard aicore-firstboot aicore-seat aicore-live-loops aicore-autologin aicore-control aicore-transcribe aicore-cpp-seat aicore-frigate aicore-ha; do
  install -m644 "$SRC/systemd/$u.service" "/etc/systemd/system/$u.service"
done
install -m644 "$SRC/systemd/aicore-kernel-update-state.service" /etc/systemd/system/aicore-kernel-update-state.service
install -m644 "$SRC/systemd/aicore-kernel-update-state.timer" /etc/systemd/system/aicore-kernel-update-state.timer
install -m644 "$SRC/systemd/aicore-reboot-care.service" /etc/systemd/system/aicore-reboot-care.service
install -m644 "$SRC/systemd/aicore-reboot-care.timer" /etc/systemd/system/aicore-reboot-care.timer
install -m644 "$SRC/systemd/aicore-testlink.service" /etc/systemd/system/aicore-testlink.service
install -m644 "$SRC/etc-aicore/build-flavor.conf" /etc/aicore/build-flavor.conf
install -m644 "$SRC/polkit/49-aicore.rules" /etc/polkit-1/rules.d/49-aicore.rules
install -m440 "$SRC/sudoers/aicore" /etc/sudoers.d/aicore
install -m644 "$SRC/etc-aicore/payload-mode.conf" /etc/aicore/payload-mode.conf
install -m644 "$SRC/etc-aicore/gpu-paths.json" /etc/aicore/gpu-paths.json
install -m644 "$SRC/etc-aicore/expectations-template.md" /etc/aicore/expectations-template.md
if [ -d "$SRC/dashboard-ui" ]; then
  rm -rf /usr/share/aicore/dashboard-ui
  cp -r "$SRC/dashboard-ui" /usr/share/aicore/dashboard-ui
fi
if [ -d "$SRC/harness-image" ]; then
  rm -rf /usr/share/aicore/harness-image
  cp -r "$SRC/harness-image" /usr/share/aicore/harness-image
fi
if [ -d "$SRC/guidance-corpus" ]; then
  rm -rf /usr/share/aicore/guidance-corpus
  cp -r "$SRC/guidance-corpus" /usr/share/aicore/guidance-corpus
fi
# Payload-directory mode normalization (browsermode6 rig
# finding): the staged cpp-seats tree landed drwxr-x---, which
# the aicore user cannot traverse — the conduit seat died at
# exec with Permission denied, and the sof-rt5682 UCM dir had
# the same mode (PipeWire reads UCM as the desktop user).
# Every shipped payload dir must be world-traversable.
for d in /usr/share/aicore/cpp-seats /usr/share/aicore/stt \
         /usr/share/aicore/seat /usr/share/aicore/payload \
         /usr/share/aicore/frigate /usr/share/aicore/ha-venv \
         /usr/share/aicore/python314 \
         /usr/share/alsa/ucm2/Intel/sof-rt5682; do
  [ -d "$d" ] && chmod 755 "$d"
done
[ -f /usr/share/aicore/cpp-seats/conduit_control ] && \
  chmod 755 /usr/share/aicore/cpp-seats/conduit_control
[ -f /usr/share/aicore/stt/whisper-cli ] && \
  chmod 755 /usr/share/aicore/stt/whisper-cli
# The conduit's seat table names /usr/share/aicore/payload/
# GLOSSARY.md as a launch component (it composes packet +
# glossary at launch and refuses without it). The base
# glossary ships in the herdr harness payload; place it at
# the payload path the manifest (PAYLOAD.md) promises.
# (browsermode6 rig finding, 2026-12-11: without this copy
# the .cpp seat FIT-FAILed on every start.)
if [ -f /usr/share/aicore/herdr-harness/payload/GLOSSARY.md ]; then
  install -d /usr/share/aicore/payload
  install -m644 /usr/share/aicore/herdr-harness/payload/GLOSSARY.md \
    /usr/share/aicore/payload/GLOSSARY.md
fi
# bundled payload artifact (small real artifact tonight: the floor scripts)
install -d /usr/share/aicore/payload
tar -czf /usr/share/aicore/payload/floor-scripts.tar.gz -C "$SRC/libexec" floor.py dashboard.py greeter.sh
( cd /usr/share/aicore/payload && sha256sum floor-scripts.tar.gz > payload-manifest.sha256 )
systemctl daemon-reload
echo "LAYER_INSTALL_OK units=4 user=aicore corpus=$(ls /usr/share/aicore/guidance-corpus 2>/dev/null | wc -l)"
