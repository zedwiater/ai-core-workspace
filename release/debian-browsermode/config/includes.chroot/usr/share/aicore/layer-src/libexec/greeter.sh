#!/bin/sh
# aicore greeter / first-run (Layer 2).
# Browsermode4 stage order — THE CRAWL ORDER (the owner's correction,
# 2026-12-10): (1) census of the hardware, (2) headroom grade +
# MODEL SIZING searched against that hardware (seat-choice.json),
# (3) the crawl INDEX built only after sizing (index.py), (4) the
# rest: harness seeding + in-image overlay, collector's first run,
# network tier (tailscale default), kernel-update state, gate
# state. Not the reverse — sizing never waits on an index.
set -eu
STATE=/var/lib/aicore
mkdir -p "$STATE"
echo "AI Core greeter — Debian track (base-agnostic layer)"
echo "Threshold numbers are PROPOSED (spec SS3), the owner's red pen pending."

# --- (0) APT SOURCES (kernel patch path, respin fix 2026-12-12) -----
# The debian-installer live install leaves the installed system
# with ONLY the install-medium cdrom line in /etc/apt/sources.list
# and no network source at all (measured on the respin rig
# install: apt-get update fetched nothing, unattended-upgrades
# found nothing, the kernel patch path was dead while its state
# file claimed health). The owner's Dec-9 ruling -- kernel
# auto-updates in the background -- is impossible in that state.
# This stage runs FIRST, before any network-dependent stage: if
# no network (http/https) source is configured, write the stock
# trixie + trixie-updates + trixie-security deb822 source and
# comment out any cdrom line (install media is not a patch
# path). Idempotent; an owner's own sources are never touched
# beyond the cdrom comment. Outcome recorded to
# /var/lib/aicore/apt-sources.json; the first-boot battery's
# apt_sources check grades it.
python3 - <<'PYEOF' || true
import glob, json, os, re, time
SRC = "/etc/apt/sources.list.d/debian.sources"
CONTENT = (
    "Types: deb\n"
    "URIs: http://deb.debian.org/debian\n"
    "Suites: trixie trixie-updates\n"
    "Components: main non-free-firmware\n"
    "Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg\n"
    "\n"
    "Types: deb\n"
    "URIs: http://security.debian.org/debian-security\n"
    "Suites: trixie-security\n"
    "Components: main non-free-firmware\n"
    "Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg\n")
def has_network_source():
    files = ["/etc/apt/sources.list"] + glob.glob(
        "/etc/apt/sources.list.d/*")
    for f in files:
        try:
            for ln in open(f):
                ln = ln.strip()
                if ln.startswith("#"):
                    continue
                if re.match(r"deb(\s+\[[^]]*\])?\s+https?://", ln):
                    return True
                if ln.startswith("URIs:") and "http" in ln:
                    return True
        except Exception:
            continue
    return False
# A sources file the image carried in with tight permissions is
# unreadable to apt's unprivileged sandbox user (measured on the
# respin's second rig install: mode 640 -> apt-cache policy
# warned Permission denied and dropped the repo table). The
# patch path must be readable by everyone apt runs as.
try:
    if os.path.exists(SRC):
        os.chmod(SRC, 0o644)
except Exception:
    pass
rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
       "network_source_before": has_network_source(),
       "wrote_sources": False, "commented_cdrom": False}
if not rec["network_source_before"]:
    with open(SRC, "w") as f:
        f.write(CONTENT)
    rec["wrote_sources"] = True
try:
    p = "/etc/apt/sources.list"
    lines = open(p).read().splitlines()
    out = []
    for ln in lines:
        if ln.strip().startswith("deb cdrom:"):
            out.append("# " + ln + "  # install medium -- not a patch path (aicore greeter)")
            rec["commented_cdrom"] = True
        else:
            out.append(ln)
    if rec["commented_cdrom"]:
        open(p, "w").write("\n".join(out) + "\n")
except Exception:
    pass
rec["network_source_after"] = has_network_source()
os.makedirs("/var/lib/aicore", exist_ok=True)
open("/var/lib/aicore/apt-sources.json", "w").write(
    json.dumps(rec, indent=1))
print("apt-sources:", rec)
PYEOF

# --- (0b) IMAGE COMPLETENESS (final-revision gate 20, metal ----
# 2026-12-14): the live-build image shipped a 0-byte /etc/hosts,
# zero SSH host keys, and the placeholder hostname
# localhost.localdomain. d-i normally creates all three; a
# manual/hand-cloned install skips d-i entirely, and the live
# image itself carries none of them. Gap-filling ONLY and
# idempotent: a real owner /etc/hosts is never overwritten (only
# the hostname mapping is appended, when absent), a real
# hostname is never renamed, existing host keys are never
# regenerated. Outcome recorded to
# /var/lib/aicore/image-completeness.json; the first-boot
# battery's image_completeness check grades it.
python3 - <<'PYEOF' || true
import glob, json, os, socket, subprocess, time
STATE = "/var/lib/aicore"
STANDARD_HOSTS = (
    "127.0.0.1 localhost\n"
    "::1 localhost ip6-localhost ip6-loopback\n"
    "fe00::0 ip6-localnet\n"
    "ff00::0 ip6-mcastprefix\n"
    "ff02::1 ip6-allnodes\n"
    "ff02::2 ip6-allrouters\n")
rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
       "hosts_written": False, "hostname_mapping_appended": False,
       "hostname_before": "", "hostname_after": "",
       "placeholder_hostname_fixed": False,
       "ssh_host_keys_generated": False}
try:
    hn = socket.gethostname()
except Exception:
    hn = ""
rec["hostname_before"] = hn
if hn.strip() in ("", "localhost", "localhost.localdomain"):
    try:
        subprocess.run(["hostnamectl", "set-hostname", "aicore"],
                       check=False)
    except Exception:
        pass
    try:
        open("/etc/hostname", "w").write("aicore\n")
    except Exception:
        pass
    hn = "aicore"
    rec["placeholder_hostname_fixed"] = True
rec["hostname_after"] = hn
hosts = ""
try:
    hosts = open("/etc/hosts").read()
except Exception:
    hosts = ""
has_localhost = False
for ln in hosts.splitlines():
    parts = ln.split()
    if parts and parts[0] == "127.0.0.1" and "localhost" in parts[1:]:
        has_localhost = True
if not hosts.strip() or not has_localhost:
    with open("/etc/hosts", "w") as f:
        f.write(STANDARD_HOSTS)
    rec["hosts_written"] = True
    hosts = open("/etc/hosts").read()
if hn and hn not in hosts.split():
    with open("/etc/hosts", "a") as f:
        f.write("127.0.1.1 %s\n" % hn)
    rec["hostname_mapping_appended"] = True
if not glob.glob("/etc/ssh/ssh_host_*_key"):
    try:
        subprocess.run(["ssh-keygen", "-A"], check=False)
    except Exception:
        pass
    rec["ssh_host_keys_generated"] = bool(
        glob.glob("/etc/ssh/ssh_host_*_key"))
os.makedirs(STATE, exist_ok=True)
open(os.path.join(STATE, "image-completeness.json"), "w").write(
    json.dumps(rec, indent=1))
print("image-completeness:", rec)
PYEOF

# --- (1) census ---------------------------------------------------
python3 /usr/libexec/aicore/census.py --out "$STATE/census" || echo "census: FAILED (floor still answers; expectation table says so)"
TIER="floor-only"
if [ -f "$STATE/census/expectations.json" ]; then
  TIER=$(python3 -c "import json;d=json.load(open('$STATE/census/expectations.json'));print(d.get('expectations',{}).get('budget',{}).get('conversation_seat','floor-only'))" 2>/dev/null || echo floor-only)
fi
cp /etc/aicore/expectations-template.md "$STATE/expectations.md"
{ echo ""; echo "## This machine (generated by greeter)"; echo "- hostname: $(hostname)"; echo "- conversation seat (census): $TIER"; echo "- census dir: $STATE/census"; echo "- generated: $(date -Is)"; } >> "$STATE/expectations.md"
python3 - <<'PYEOF' || true
import json, time
rec = {"tier_formed": None, "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
try:
    d = json.load(open("/var/lib/aicore/census/expectations.json"))
    rec["tier_formed"] = (d.get("expectations", {}).get("budget", {})
                          .get("conversation_seat", "floor-only"))
except Exception:
    rec["tier_formed"] = "floor-only"
open("/var/lib/aicore/census/greeter.json", "w").write(json.dumps(rec, indent=1))
PYEOF

# --- survey.json for the Crawl pane (this machine's own facts) ----
python3 - <<'PYEOF' || true
import glob, json, os, platform, shutil, socket, time
find = {"host": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "cpu": {"model": platform.processor() or "x86_64",
                "logical_threads": os.cpu_count() or 0},
        "disk_free_gb": round(shutil.disk_usage("/").free / 1e9, 1)}
try:
    mem = {}
    for ln in open("/proc/meminfo"):
        k, v = ln.split(":", 1)
        mem[k.strip()] = int(v.split()[0]) // 1024
    find["ram"] = {"total_mb": mem.get("MemTotal", 0),
                   "available_mb": mem.get("MemAvailable", 0)}
except Exception:
    pass
try:
    exp = json.load(open("/var/lib/aicore/census/expectations.json"))
    find["gpus"] = exp.get("gpus", [])
except Exception:
    pass
tools = ["herdr", "firefox-esr", "guvcview", "obs-studio", "blueman",
         "tailscale", "fswebcam", "mpv", "pcmanfm"]
find["binaries"] = {t: bool(shutil.which(t)) for t in tools}
ports = []
try:
    for ln in open("/proc/net/tcp").read().splitlines()[1:]:
        p = ln.split()
        if p[3] == "0A":
            ports.append(int(p[1].split(":")[1], 16))
except Exception:
    pass
find["listening_ports"] = sorted(set(ports))
rec = {"generated": "greeter survey (browsermode4) — this machine's "
                    "census facts in the Crawl pane's shape",
       "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "findings": find}
open("/var/lib/aicore/census/survey.json", "w").write(json.dumps(rec, indent=1))
print("survey: written /var/lib/aicore/census/survey.json")
PYEOF

# --- (1b) DRIVER CONFORMANCE (the owner's ruling, 2026-12-10) --------
# Initialization like a normal OS: detect the hardware (census,
# above), conform drivers to THAT hardware, and only then set
# loops/tiers/paths against it. This stage records, for the
# device classes the loops depend on, which driver the kernel
# actually bound — before any loop config exists. A device with
# no driver bound is named in the record (and in the first-boot
# battery's hardware_conformance check), never silently
# assumed away.
python3 /usr/libexec/aicore/conformance.py || echo "conformance: FAILED (the first-boot battery names it)"

# --- (2) headroom grade + MODEL SIZING (before any index) ---------
python3 /usr/libexec/aicore/headroom.py || echo "headroom: FAILED (loopconfig absent; dashboard shows it absent)"

# --- (2b) .cpp SEAT TABLE + STT CONFIG (browsermode6, D4/D1) -----
# The .cpp conduit (conduit_control) reads its seat table at
# runtime — nothing about this machine is hardcoded in it. The
# greeter writes the table for THIS machine from the staged
# template: the bundled floor model, driven by the in-image
# llama-server, on its own port, woken with the in-image packet +
# the payload GLOSSARY (the conduit composes them and records
# both hashes in its seat receipts). Written once; the owner's
# later edits are never clobbered.
python3 - <<'PYEOF' || true
import json, os, shutil, socket, time
STATE = "/var/lib/aicore"
CPP = os.path.join(STATE, "cpp-seats")
os.makedirs(os.path.join(CPP, "home"), exist_ok=True)
# The conduit resolves the seat packet relative to its home
# (/var/lib/aicore/cpp-seats); the packet ships in the image
# at /usr/share/aicore/cpp-seats/. Copy it into the home —
# without it the conduit FIT-FAILs ("packet missing/empty")
# and the .cpp seat never starts (browsermode6 rig finding,
# 2026-12-11). Idempotent; an owner's edited packet is kept.
_packet_src = "/usr/share/aicore/cpp-seats/packet-aicore-seat.md"
_packet_dst = os.path.join(CPP, "packet-aicore-seat.md")
if os.path.exists(_packet_src) and not os.path.exists(_packet_dst):
    shutil.copyfile(_packet_src, _packet_dst)
    print("cpp-seats: launch packet placed in the conduit home")
table_path = os.path.join(CPP, "seats.json")
if not os.path.exists(table_path):
    seat = {"bin": "/usr/share/aicore/seat/llama-server",
            "command_override": None,
            "ctx_configured": 2048, "ctx_effective": 2048,
            "ctx_note": "matches aicore-seat.service's -c 2048",
            "flags": ["--host", "127.0.0.1", "--alias",
                      "aicore-seat-cpp", "--temp", "0.3",
                      "--n-gpu-layers", "0", "-np", "1"],
            "host": socket.gethostname(),
            "kind": "llama-server", "launch_note": "",
            "model": "Qwen2.5-0.5B-Instruct Q4_K_M (bundled floor)",
            "model_file": "/usr/share/aicore/seat/model.gguf",
            "name": "aicore-seat-cpp", "on_demand": False,
            "packet": "packet-aicore-seat.md",
            "packet_application": "conduit_control composes the "
                "applied packet (packet + GLOSSARY) at launch and "
                "writes it under the conduit home's applied/ dir; "
                "the receipt records both SHA-256 hashes. The "
                "llama-server build in this image has no native "
                "system-prompt flag wired for it, so the applied "
                "packet is the seat's standing instruction file "
                "on disk — the mechanism is recorded as it is, "
                "not as an assumed injection.",
            "pinned": False, "port": 11436,
            "role": "The .cpp seat: the bundled small model, "
                    "launched THROUGH the conduit (packet + "
                    "glossary composed, fit-checked, receipted) "
                    "instead of directly — the custom-seats path "
                    "running in-image.",
            "temp": 0.3, "unit": "aicore-cpp-seat.service"}
    table = {"glossary_file": "/usr/share/aicore/payload/GLOSSARY.md",
             "issued": time.strftime("%Y-%m-%d"),
             "note": "Written by the AI Core greeter for THIS "
                     "machine (browsermode6). The conduit reads "
                     "this file at runtime; edit it to add seats "
                     "(the format is cpp-conduit's "
                     "seats.example.json, staged beside the "
                     "source under /usr/share/aicore/cpp-seats/).",
             "seats": [seat], "version": "aicore-1"}
    with open(table_path, "w") as f:
        json.dump(table, f, indent=1)
    print("cpp-seats: table written for this machine")
# STT config: present only when the offline engine payload is
# staged in the image — dictation and the transcription worker
# read this file and say "no offline engine" when it is absent.
STT_SRC = "/usr/share/aicore/stt"
if os.path.exists(os.path.join(STT_SRC, "whisper-cli")) and \
        not os.path.exists(os.path.join(STATE, "stt.json")):
    cfg = {"engine": "whisper.cpp", "bin": os.path.join(
               STT_SRC, "whisper-cli"),
           "model": os.path.join(STT_SRC, "model.bin"),
           "model_name": "ggml-base.en (offline, on this machine)",
           "sample": os.path.join(STT_SRC, "sample-jfk.wav")}
    with open(os.path.join(STATE, "stt.json"), "w") as f:
        json.dump(cfg, f, indent=1)
    print("stt: offline engine configured (whisper.cpp)")
PYEOF

# --- (2c) Frigate + Home Assistant seeding --------------------------
# Dashboard-expansion spec (2026-12-10): both ship installed
# and active on the node, conformed to what THIS install
# found. Frigate's config is generated by frigate-config.py
# (found cameras enroll automatically; the owner adds more
# from the dashboard's Frigate tab). HA gets a minimal
# own-config seeded once — name + the installer's timezone +
# default_config — and discovers the home itself from there.
mkdir -p "$STATE/frigate" "$STATE/ha-config"
if [ ! -f "$STATE/ha-config/configuration.yaml" ]; then
  TZNAME=$(cat /etc/timezone 2>/dev/null || echo UTC)
  cat > "$STATE/ha-config/configuration.yaml" <<EOF
# Home Assistant on this AI Core node — seeded by the greeter
# from THIS install (no other install's configuration; the
# profile scrub forbids it). Complete the owner's onboarding
# in the HA UI; everything here stays editable.
homeassistant:
  name: AI Core Node
  time_zone: $TZNAME
  unit_system: metric
  currency: USD
default_config:
logger:
  default: warning
EOF
  echo "ha: seeded minimal own-config (tz $TZNAME)"
fi
chown -R aicore:aicore "$STATE/ha-config" 2>/dev/null || true
python3 /usr/libexec/aicore/frigate-config.py 2>/dev/null || \
  echo "frigate: config generation deferred"

# --- (2c2) HA ONBOARDING RECORD (the owner's D-2 ruling, ------
# 2026-12-11): what had to be done to get Home Assistant
# functional on THIS node is guided onboarding content — for
# the user and for any agent working on this machine — fitted
# to the devices this install actually found, never silent
# machinery. The record is written from this machine's own
# facts (the HA build receipt, the seeded config, the found
# devices); the dashboard's Home/Setup surfaces show it, and
# AICORE-START-HERE.txt carries the plain-language version.
python3 - <<'PYEOF' || true
import glob, json, os, time
STATE = "/var/lib/aicore"
ha = {"written": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
ver = ""
try:
    ver = open("/usr/share/aicore/ha-venv/HA-VERSION.txt").read().strip()
except Exception:
    pass
ha["version_receipt"] = ver or "HA-VERSION.txt absent at greeter time"
ha["what_was_done"] = [
    "Home Assistant Core was installed at image build time "
    "into its own Python venv at /usr/share/aicore/ha-venv "
    "(HA's documented bare-metal path) and runs as the "
    "aicore-ha.service unit, as the aicore user, against "
    "this machine's own config dir /var/lib/aicore/ha-config.",
    "The venv's interpreter is a staged Python 3.14 "
    "(/usr/share/aicore/python314): the clean HA line "
    "(2026.12) requires Python >= 3.14.2 and this system's "
    "stock Python is 3.13, which stays untouched — only HA "
    "runs on 3.14. (If the build fell back to the newest "
    "line the stock Python can install, HA-VERSION.txt "
    "says so on its face, with the reason.)",
    "Two small auth libraries ride in the venv AT HOME "
    "ASSISTANT'S OWN VERSION PINS (pyotp + PyQRCode, from "
    "HA's requirements for this line). Why: HA's first-start "
    "auth setup installs them itself; if different versions "
    "are already present it tries to swap them inside a "
    "venv it cannot write to and lands in recovery mode "
    "with :8123 unanswered (a measured failure on this "
    "project, 2026-12-10 — the pins exist so it never "
    "recurs).",
    "A minimal config was seeded for THIS machine only: "
    "name 'AI Core Node' and the timezone the installer "
    "chose. No other install's HA configuration exists on "
    "this node (profile scrub).",
]
tz = "UTC"
try:
    tz = open("/etc/timezone").read().strip() or "UTC"
except Exception:
    pass
vids = sorted(glob.glob("/dev/video*"))
cards = []
try:
    for ln in open("/proc/asound/cards"):
        ln = ln.strip()
        if ln and ln[0].isdigit():
            cards.append(ln)
except Exception:
    pass
ha["fitted_to_this_install"] = {
    "time_zone": tz,
    "video_devices_found": vids,
    "audio_cards_found": cards,
    "note": "Cameras this install found are enrolled in "
            "Frigate (this node's security surface). Home "
            "Assistant discovers the home's own devices "
            "(lights, switches, sensors on the local "
            "network) itself once the owner account exists — "
            "what it finds depends on this home, so nothing "
            "about any other home is pre-loaded."}
ha["your_steps"] = [
    "Create the owner account: open the dashboard's Home "
    "tab (or http://127.0.0.1:8123) and follow HA's own "
    "first-visit onboarding — that account is yours; the "
    "system ships with no HA user and no HA password.",
    "Then add your home's devices from HA's Settings -> "
    "Devices & Services; HA proposes integrations for what "
    "it discovers on your network.",
    "Everything stays editable: the config is "
    "/var/lib/aicore/ha-config/configuration.yaml and the "
    "service is aicore-ha.service."]
with open(os.path.join(STATE, "ha-onboarding.json"), "w") as f:
    json.dump(ha, f, indent=1)
print("ha-onboarding: record written "
      "(fitted: %d video device(s), %d audio card(s), tz %s)"
      % (len(vids), len(cards), tz))
PYEOF

# --- (2d) MODEL NETPULLER (browsermode6, the owner's correction) ----
# Census -> aptitude (2) -> NOW the payload: netpuller is the
# default — download the aptitude-matched model, hash-verify it,
# seat it; the bundled floor is the fallback on any failure and
# the air-gap choice (PAYLOAD_MODE=bundled). The chain receipts
# land in payload-stage/model-payload.json. Runs before the index
# so the roster and receipts describe the seated model. Seats are
# restarted afterward so the running seat IS the seated model.
python3 /usr/libexec/aicore/model-netpull.py || \
  echo "model-netpull: FAILED (bundled floor remains seated)"
systemctl try-restart aicore-seat.service 2>/dev/null || true
systemctl try-restart aicore-cpp-seat.service 2>/dev/null || true

# --- (3) the crawl index, built AFTER sizing ----------------------
python3 /usr/libexec/aicore/index.py || echo "index: FAILED (search lanes will say so)"

# --- (4a) Herdr harness seeding + IN-IMAGE overlay -----------------
HARNESS_SRC=/usr/share/aicore/herdr-harness
OVERLAY=/usr/share/aicore/harness-image
if [ -d "$HARNESS_SRC" ]; then
  for HOME_DIR in /home/*; do
    [ -d "$HOME_DIR" ] || continue
    U=$(basename "$HOME_DIR")
    if [ ! -d "$HOME_DIR/aicore-harness" ]; then
      cp -r "$HARNESS_SRC" "$HOME_DIR/aicore-harness"
      echo "harness: seeded $HOME_DIR/aicore-harness from $HARNESS_SRC"
    fi
    # The in-image overlay replaces the PC-build panes: no pane on
    # this machine points at another machine's paths (browsermode3
    # metal verdict). Applied every greeter run — idempotent.
    if [ -d "$OVERLAY" ]; then
      cp "$OVERLAY"/*.py "$HOME_DIR/aicore-harness/harness/"
      echo "harness: in-image overlay applied from $OVERLAY"
    fi
    if ! grep -q "AICORE_HARNESS_WIRING" "$HOME_DIR/.bashrc" 2>/dev/null; then
      { echo "# AICORE_HARNESS_WIRING (greeter, browsermode4)";
        echo "export AICORE_HARNESS_HOME=\"\$HOME/aicore-harness\"";
        echo "export AI_CORE_CLI_STATE=\"/var/lib/aicore/census\"";
      } >> "$HOME_DIR/.bashrc"
    fi
    chown -R "$U:$U" "$HOME_DIR/aicore-harness" "$HOME_DIR/.bashrc" 2>/dev/null || true
  done
  python3 - <<'PYEOF' || true
import json, time
rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
       "harness_home": "~/aicore-harness (seeded copy of /usr/share/aicore/herdr-harness)",
       "overlay": "/usr/share/aicore/harness-image applied over the seeded harness (common, overview, crawl, gate, vms + help pane) — panes read /var/lib/aicore only",
       "env": {"AICORE_HARNESS_HOME": "$HOME/aicore-harness",
               "AI_CORE_CLI_STATE": "/var/lib/aicore/census"}}
open("/var/lib/aicore/harness-env.json", "w").write(json.dumps(rec, indent=1))
PYEOF
fi

# --- (4b) collector's first run (dashboard + panes share it) ------
python3 /usr/libexec/aicore/collect-image.py || echo "collect: FAILED (dashboard collects on its own schedule anyway)"

# --- (4c) network tier default: tailscale (Dec 9 ruling) ----------
# The package + service are IN the image and the service is enabled
# at bake-in — setup runs automatically; the one remaining step is
# the user's own account auth, and the record + the START-HERE
# notice say so on their face.
if [ ! -f "$STATE/network-tier.json" ]; then
  python3 - <<'PYEOF' || true
import json, subprocess, time
state = "pending-auth"
try:
    r = subprocess.run(["tailscale", "status"], capture_output=True,
                       text=True, timeout=10)
    if r.returncode == 0:
        state = "up"
except Exception:
    pass
rec = {"mode": "tailscale", "state": state,
       "note": "Default tier (Dec 9 ruling): tailscale is installed and its service enabled automatically at install. One user step remains: run `sudo tailscale up --ssh` and authenticate with your account (--ssh also turns on Tailscale SSH, so you can reach this machine over your tailnet). Opt out by choosing mode air-gapped (no overlay network).",
       "recorded": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
open("/var/lib/aicore/network-tier.json", "w").write(json.dumps(rec, indent=1))
print(f"network-tier: tailscale default recorded ({state})")
PYEOF
fi

# --- (4d) START-HERE notice in each home (first-login reading) ----
for HOME_DIR in /home/*; do
  [ -d "$HOME_DIR" ] || continue
  if [ ! -f "$HOME_DIR/AICORE-START-HERE.txt" ]; then
    cat > "$HOME_DIR/AICORE-START-HERE.txt" <<'EOF'
AI CORE — START HERE
====================
This machine booted AI Core OS. Three things are YOUR steps, by
design — everything else already ran:

1. TAILSCALE — installed and running, waiting on your account:
   open a terminal (Ctrl+Alt+T) and run:  sudo tailscale up --ssh
   (--ssh also lets you reach this machine over your tailnet.)
2. AGENT MICROVM — optional, and yours to start (it asks for a
   free Docker account): menu -> Set Up the Agent MicroVM.
3. SSH — this machine accepts key-only SSH. Your key file is
   already staged: paste your public key into
   ~/.ssh/authorized_keys (the file explains itself), then
   ssh in from your other computer.
4. FRONTIER API (optional) — the local model answers on its
   own; if you want a big cloud model for hard questions, open
   the dashboard's API tab and paste your provider key. It is
   stored on this machine only.
5. HOME ASSISTANT — installed and running on this machine,
   waiting on its owner account: open the dashboard's Home
   tab and follow Home Assistant's first-visit onboarding.
   What was done to make HA work here (its own Python 3.14,
   its pinned auth libraries, the seeded config) and why is
   written up in the dashboard's Setup surface and in
   /var/lib/aicore/ha-onboarding.json — fitted to the
   devices this install found.
6. SUDO — stays your hand. Nothing here sends or publishes.
7. TESTING WITH CLAUDE — this is a TEST build, so it carries
   a testing-only door (the Muse Test Link): once step 1's
   Tailscale sign-in completes, this machine announces
   itself ready on your tailnet ONLY (never the LAN, never
   the public internet) and Muse can be approved — in
   your Muse app, per address — to reach SSH and the
   dashboard directly for the test session. SSH stays
   key-only; no password opens this door. It is ON by
   default in test builds; turn it off any time with:
   aicore-test-link off   (status: aicore-test-link status)
   Production builds do not carry this door at all.

Already done for you at first boot: the crawl (hardware ->
driver conformance -> model sizing -> index), the headroom-
graded loop setup, the first-boot firing test (see the
dashboard's Overview), the always-seat (ask it in the
dashboard's Ask tab or: aicore-seat "your question"), the
.cpp seat beside it (aicore-seat-cpp — the same model woken
through the conduit, packet and all), offline dictation and
transcription (the Ask tab's mic button works with no key;
recorded audio segments are transcribed on this machine),
kernel auto-update, and the Herdr window (taskbar button
or: aicore-herdr). Kernel updates install in the background;
when one needs a reboot, the machine reboots ONLY at your
update window — 03:30 by default, recorded at install in
/var/lib/aicore/update-window.json, changeable any time
(aicore-update-window set HH:MM, or the dashboard's Setup
surface) — and you are told 2 hours ahead: a desktop
notification, a dashboard notice, and the assistant answers
"reboot" with the scheduled time. Frigate and Home
Assistant are installed
and running on this machine (the dashboard's Frigate and
Home tabs open them) — cameras this install found are
already enrolled in Frigate, and Frigate listens on this
machine only (loopback): its API is unauthenticated by
design, so it is not offered to your network. To grow this machine — add a
camera, enroll it in Frigate, add a mic-watch loop, a voice
command — each tab carries its own add/adjust controls, and
the dashboard's Setup tab has an Expansion section that
walks each one.

Full instructions live in the Herdr window's Help & Adjust tab.
EOF
    chown "$(basename "$HOME_DIR"):$(basename "$HOME_DIR")" "$HOME_DIR/AICORE-START-HERE.txt" 2>/dev/null || true
  fi
done

# --- (4e) kernel auto-update state export, first copy -------------
python3 /usr/libexec/aicore/kernel-update-state.py || echo "kernel-update-state: export failed (Updates view will show it absent)"

# --- (4e2) REBOOT WINDOW (the owner's D-3 ruling, 2026-12-11) ------
# Updates install in the background, but a kernel only takes
# effect at a reboot — and a reboot is never a surprise. The
# scheduler choice is recorded NOW, at install: the default
# window (03:30) unless the owner has already set their own,
# rendered into the unattended-upgrades config, and printed
# here + in START-HERE so it is CHOSEN AND KNOWN. The
# aicore-reboot-care timer announces any pending kernel
# reboot 2 hours ahead (delta + dashboard + toast + the
# floor's `reboot` answer).
python3 /usr/libexec/aicore/update-window.py ensure || \
  echo "update-window: FAILED (the Setup surface will show it absent)"

# --- (4h) MUSE TEST LINK (the owner's ruling, 2026-12-11) --------
# A testing-only door, baked into TEST builds only: the
# greeter records the "Testing with Muse" toggle here —
# default ON on a test build, absent on a production build
# (the build flavor stamp in /etc/aicore/build-flavor.conf
# decides). The aicore-testlink service does the rest once
# Tailscale authenticates: key-only sshd up, Tailscale SSH,
# and a ready endpoint bound to the tailnet interface only.
# The owner's own record is never clobbered; the toggle is
# theirs any time after: aicore-test-link on|off|status.
python3 /usr/libexec/aicore/test-link.py ensure || \
  echo "test-link: FAILED (the first-boot battery names it)"

# --- (4f) gate state, initial (first-boot test refines it) --------
if [ ! -f "$STATE/gate-state.json" ]; then
  python3 - <<'PYEOF' || true
import json, time
rec = {"updated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
       "conditions": [
           {"n": 1, "state": "pending",
            "title": "First-boot firing test — this machine's loops",
            "evidence": "written by aicore-firstboot from "
                        "setup-record.json when the test runs"},
           {"n": 2, "state": "not_started",
            "title": "Phase 7 gate — an upstream project gate",
            "evidence": "the repo-push gate is decided upstream "
                        "of this node; this standalone node keeps "
                        "no copy and invents none"}]}
open("/var/lib/aicore/gate-state.json", "w").write(json.dumps(rec, indent=1))
print("gate-state: initial written")
PYEOF
fi

# --- (4g) state permissions + group seats (browsermode5, item 3)
# The state dir is root:aicore 2775 (setgid) from install-layer;
# the writer units run UMask=0002 so their files land group-
# writable. This pass seats every human user in the aicore group
# (idempotent; aicore-autologin.service does the same before the
# display manager on installed boots) and normalizes the files
# the adjustment tools write, so aicore-adjust works AS THE
# DESKTOP USER — proven that way in the browsermode5 test.
for HOME_DIR in /home/*; do
  [ -d "$HOME_DIR" ] || continue
  U=$(basename "$HOME_DIR")
  id -nG "$U" 2>/dev/null | tr ' ' '\n' | grep -qx aicore ||
    usermod -aG aicore "$U" 2>/dev/null || true
done
mkdir -p "$STATE/deltas" "$STATE/captures"
chgrp aicore "$STATE/deltas" "$STATE/captures" 2>/dev/null || true
chmod 2775 "$STATE/deltas" "$STATE/captures" 2>/dev/null || true
for f in loopconfig.json changes.jsonl planner.json; do
  if [ -f "$STATE/$f" ]; then
    chgrp aicore "$STATE/$f" 2>/dev/null || true
    chmod 0664 "$STATE/$f" 2>/dev/null || true
  fi
done

{ echo ""; echo "## Crawl order (browsermode4)"; echo "- census -> headroom + model sizing (seat-choice.json) -> index (index.json) -> harness/collector/network/kernel-state. Model size is searched against hardware BEFORE indexing (the owner's correction, 2026-12-10)."; } >> "$STATE/expectations.md"

cat "$STATE/expectations.md"
echo "GREETER_OK tier=$TIER"
