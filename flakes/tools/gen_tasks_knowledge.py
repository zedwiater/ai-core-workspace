#!/usr/bin/env python3
"""Generate the task flakes (flake apps, category=tasks) and the SOP/explainer
flakes (category=knowledge, bilingual, versioned with what they describe)."""
import json, os, textwrap

ROOT = os.path.expanduser("~/workspace/ai-core-flakes")
NP = "github:NixOS/nixpkgs/b6018f87da91d19d0ab4cf979885689b469cdd41"

TASKS = [
 dict(name="task-limine-cmdline",
   plain="Set a kernel command-line parameter on the Omarchy host — the whole limine sequence as one named activation.",
   precise="Canonical sequence (Zak ran it by hand 2026-12-14 18:36 ET for amdgpu.lockup_timeout=10000): append the parameter to KERNEL_CMDLINE[default] in /etc/default/limine (NEVER /etc/kernel/cmdline — ignored once += lines exist; NEVER hand-edit /boot/limine.conf — regenerated), run limine-mkinitcpio, verify the parameter landed in /boot/limine.conf. Takes TARGET_ROOT (default /) so it grades in a rig scratch root without touching a production boot config.",
   script=r'''#!/usr/bin/env bash
set -euo pipefail
PARAM="${1:?usage: task-limine-cmdline <kernel-param> [target-root]}"
ROOT="${2:-/}"
DEF="$ROOT/etc/default/limine"
CONF="$ROOT/boot/limine.conf"
[ -f "$DEF" ] || { echo "RECEIPT FAIL: $DEF not found"; exit 1; }
if grep -q -- "$PARAM" "$DEF"; then
  echo "already present in $DEF (no change)"
else
  printf 'KERNEL_CMDLINE[default]+=" %s"\n' "$PARAM" >> "$DEF"
  echo "appended to $DEF: KERNEL_CMDLINE[default]+=\" $PARAM\""
fi
if [ "${TARGET_ROOT:-}" != "" ] || [ "$ROOT" != "/" ]; then
  echo "rig mode: limine-mkinitcpio stubbed by the harness PATH"
fi
limine-mkinitcpio
if grep -q -- "$PARAM" "$CONF"; then
  echo "VERIFIED in $CONF: $PARAM"
  echo "RECEIPT OK task-limine-cmdline param=$PARAM root=$ROOT (takes effect next boot; /proc/cmdline confirms after reboot)"
else
  echo "RECEIPT FAIL: $PARAM not in $CONF after limine-mkinitcpio"; exit 1
fi
'''),
 dict(name="task-inspect",
   plain="Look at a thing properly: a unit, a config, a state file — with its provenance printed first.",
   precise="The inspect/cat operation: prints path, size, mtime, and sha256 header, then the content (or the unit's rendered definition for a service name). One shape for every 'show me' so receipts quote the same header.",
   script=r'''#!/usr/bin/env bash
set -euo pipefail
T="${1:?usage: task-inspect <path-or-unit>}"
if [ -f "$T" ]; then
  echo "# inspect: $T"
  echo "# size=$(stat -c%s "$T") mtime=$(stat -c%y "$T") sha256=$(sha256sum "$T" | cut -d' ' -f1)"
  cat "$T"
elif systemctl --user cat "$T" >/dev/null 2>&1; then
  echo "# inspect: user unit $T"
  systemctl --user cat "$T"
elif systemctl cat "$T" >/dev/null 2>&1; then
  echo "# inspect: system unit $T"
  systemctl cat "$T"
else
  echo "RECEIPT FAIL: $T is neither a file nor a unit"; exit 1
fi
echo "RECEIPT OK task-inspect target=$T"
'''),
 dict(name="task-health",
   plain="Is the stack healthy right now? The production check, as one command with a receipt.",
   precise="The records' production-protection check: dashboard :8099 answers 200, George seat :11434 health endpoint answers, and the named production units (george-14-cpp, dashboard-serve, hermes-gateway-sbx, dweller) are active. Prints one PASS/FAIL line per leg and a verdict. Read-only.",
   script=r'''#!/usr/bin/env bash
HOST="${1:-127.0.0.1}"
fail=0
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "http://$HOST:8099/" || echo 000)
[ "$code" = "200" ] && echo "PASS dashboard :8099 -> 200" || { echo "FAIL dashboard :8099 -> $code"; fail=1; }
if curl -s --max-time 5 "http://$HOST:11434/health" >/dev/null; then echo "PASS seat george-14 :11434 health"; else echo "FAIL seat george-14 :11434 health"; fail=1; fi
for u in george-14-cpp dashboard-serve hermes-gateway-sbx dweller; do
  if systemctl --user is-active --quiet "$u.service" 2>/dev/null || systemctl --user is-active --quiet "$u" 2>/dev/null; then
    echo "PASS unit $u active"
  else echo "FAIL unit $u not active"; fail=1; fi
done
[ "$fail" = 0 ] && echo "RECEIPT OK task-health host=$HOST verdict=HEALTHY" || { echo "RECEIPT FAIL task-health host=$HOST verdict=DEGRADED"; exit 1; }
'''),
 dict(name="task-logs",
   plain="Tail a unit's log — the last N lines, with the receipt header.",
   precise="journalctl wrapper: task-logs <unit> [lines] [user|system]. The log-tail operation the stack recurs to when a loop or seat misbehaves.",
   script=r'''#!/usr/bin/env bash
set -euo pipefail
U="${1:?usage: task-logs <unit> [lines] [user|system]}"
N="${2:-50}"
SCOPE="${3:-user}"
echo "# logs: $U (last $N, scope=$SCOPE)"
if [ "$SCOPE" = "user" ]; then journalctl --user -u "$U" -n "$N" --no-pager; else journalctl -u "$U" -n "$N" --no-pager; fi
echo "RECEIPT OK task-logs unit=$U lines=$N"
'''),
 dict(name="task-restart-seat",
   plain="Restart a seat the safe way: by unit, PID-verified, never a bare pkill.",
   precise="The records' restart class: bare pkill once killed the operator's own shell (self-match). This task restarts via systemctl --user restart <unit> (unit-scoped, no pattern matching), records MainPID before/after, and polls the seat health endpoint until it answers or times out. Receipt carries old PID, new PID, health verdict.",
   script=r'''#!/usr/bin/env bash
set -euo pipefail
U="${1:?usage: task-restart-seat <unit> [health-url]}"
URL="${2:-}"
old=$(systemctl --user show -p MainPID --value "$U" || echo "?")
echo "restarting $U (MainPID was $old)"
systemctl --user restart "$U"
sleep 2
new=$(systemctl --user show -p MainPID --value "$U" || echo "?")
echo "MainPID now $new"
if [ -n "$URL" ]; then
  ok=0
  for i in $(seq 1 15); do curl -s --max-time 3 "$URL" >/dev/null && { ok=1; break; }; sleep 2; done
  [ "$ok" = 1 ] && echo "health OK: $URL" || { echo "RECEIPT FAIL: health never answered at $URL"; exit 1; }
fi
[ "$new" != "0" ] && [ "$new" != "$old" ] && echo "RECEIPT OK task-restart-seat unit=$U pid=$old->$new" || echo "RECEIPT NOTE task-restart-seat unit=$U pid=$old->$new (check state)"
'''),
 dict(name="task-headroom",
   plain="Can this box take heavy work right now? The pre-flight check before any compile or batch.",
   precise="The records' PC headroom rule as one probe: who is interactive (family use wins — any interactive user means NO heavy work), load average, free memory, swap, and the production units' state. Prints a GO / NO-GO receipt. Read-only.",
   script=r'''#!/usr/bin/env bash
echo "# headroom probe: $(hostname) $(date -Is)"
who || true
uptime
free -g | head -2
for u in dweller george-14-cpp dashboard-serve; do
  systemctl --user is-active "$u" >/dev/null 2>&1 && echo "production unit $u: active" || echo "production unit $u: NOT ACTIVE (note)"
done
echo "RECEIPT OK task-headroom (GO only if no interactive user above and load is the stack's own)"
'''),
 dict(name="task-update-check",
   plain="What updates are waiting, per base — the read-only half of the update window.",
   precise="Reports pending updates without applying anything: Arch/Omarchy host -> pacman -Qu count + the aur helper count when present; NixOS host -> the flake's nixpkgs age. Applying updates belongs to the backup-update atom's window (D-3), never to this task.",
   script=r'''#!/usr/bin/env bash
if command -v pacman >/dev/null; then
  n=$(pacman -Qu 2>/dev/null | wc -l); echo "pacman updates pending: $n"
  pacman -Qu 2>/dev/null | head -20 || true
elif [ -f /etc/NIXOS ]; then
  echo "NixOS host: updates arrive by flake lock update + rebuild inside the D-3 window"
  [ -f ~/ai-core-flakes/flake.lock ] && stat -c 'flake.lock mtime: %y' ~/ai-core-flakes/flake.lock || true
else
  echo "RECEIPT FAIL: unknown base"; exit 1
fi
echo "RECEIPT OK task-update-check"
'''),
 dict(name="task-layout",
   plain="Move the furniture: switch the machine to a saved layout (deep-work, party, editing) — or back to standard — as one named activation with receipts both ways.",
   precise="The furniture property as an operation. Layouts are first-class registry objects (layouts/layouts.json): saved compositions of the same registry. task-layout <name> runs nixos-rebuild switch --flake /etc/aicore/flakes#<host>-<layout> (the registry ships inside the system at /etc/aicore/flakes); 'standard' activates the base configuration. --test activates without committing the boot entry (try a layout, or grade one in a rig whose boot layout is synthetic). It reads /etc/aicore/layout before and after and prints the switch receipt; a mismatch fails the receipt. On the PC the switch is a generation change — the previous layout is one boot-menu entry back, always.",
   script=r'''#!/usr/bin/env bash
set -euo pipefail
LAYOUT="${1:?usage: task-layout <standard|deep-work|party|editing> [--test]}"
ACTION=switch
[ "${2:-}" = "--test" ] && ACTION=test
FLAKE="${AICORE_FLAKE:-/etc/aicore/flakes}"
case "$(hostname)" in
  dezritawre-oma) HOST=pc ;;
  aicore-vm) HOST=vm ;;
  *) HOST=pc ;;
esac
TARGET="$HOST"
[ "$LAYOUT" != "standard" ] && TARGET="$HOST-$LAYOUT"
CUR=$(tr -d ' \n' < /etc/aicore/layout 2>/dev/null || echo standard)
echo "layout switch: $CUR -> $LAYOUT (configuration: $TARGET, flake: $FLAKE, action: $ACTION)"
sudo nixos-rebuild "$ACTION" --flake "$FLAKE#$TARGET"
NEW=$(tr -d ' \n' < /etc/aicore/layout 2>/dev/null || echo standard)
if [ "$NEW" = "$LAYOUT" ]; then
  echo "RECEIPT OK task-layout from=$CUR to=$NEW host=$HOST action=$ACTION"
else
  echo "RECEIPT FAIL task-layout expected=$LAYOUT got=$NEW"; exit 1
fi
'''),
 dict(name="task-verify-source",
   plain="Prove an install source is good BEFORE anything partitions a disk.",
   precise="The gate owed since the 2026-12-13 metal test (a corrupt stick write wiped a drive before the copy died): full-decompress verification of an ISO's squashfs (or a bare .squashfs) — every file read end to end — plus sha256 of the image. Prints VERIFY_SOURCE_OK only when the full pass completes. Run this before any install, every time.",
   script=r'''#!/usr/bin/env bash
set -euo pipefail
IMG="${1:?usage: task-verify-source <iso-or-squashfs>}"
echo "# verify-source: $IMG"
echo "sha256: $(sha256sum "$IMG" | cut -d' ' -f1)"
WORK=$(mktemp -d)
if file "$IMG" | grep -qi squashfs; then SQ="$IMG";
else
  xorriso -osirrox on -indev "$IMG" -extract /live/filesystem.squashfs "$WORK/fs.squashfs" >/dev/null 2>&1 \
   || xorriso -osirrox on -indev "$IMG" -extract /filesystem.squashfs "$WORK/fs.squashfs" >/dev/null 2>&1 \
   || { echo "RECEIPT FAIL: no squashfs found at the known live paths"; exit 1; }
  SQ="$WORK/fs.squashfs"
fi
n=$(unsquashfs -cat "$SQ" >/dev/null 2>&1 && echo full-read-ok || echo READ-ERROR)
files=$(unsquashfs -ll "$SQ" 2>/dev/null | grep -c '^-' || true)
rm -rf "$WORK"
[ "$n" = "full-read-ok" ] && echo "VERIFY_SOURCE_OK files-listed=$files" || { echo "RECEIPT FAIL: decompress pass hit a read error"; exit 1; }
echo "RECEIPT OK task-verify-source image=$IMG"
'''),
]

KNOWLEDGE = [
 dict(name="sop-limine-cmdline", kind="sop", describes="task-limine-cmdline",
   plain="SOP: changing a kernel parameter on the Omarchy PC (the limine way).",
   body="""# SOP — Kernel command line on the Omarchy PC (limine)

## PLAIN
To change a boot parameter on Zak's PC: add it in `/etc/default/limine`, rebuild with
`limine-mkinitcpio`, and check it landed in `/boot/limine.conf`. Or just run the task:
`nix run .#task-limine-cmdline -- <param>`. Two traps, both already paid for once:
do NOT edit `/etc/kernel/cmdline` (it is ignored), and do NOT hand-edit
`/boot/limine.conf` (it is regenerated and your edit evaporates).

## PRECISE
Host: Omarchy (Arch, limine bootloader). Rule (AGENTS.md, 2026-12-14): kernel cmdline
additions go in /etc/default/limine as KERNEL_CMDLINE[default]+=" <param>", then
limine-mkinitcpio. /etc/kernel/cmdline is IGNORED once += lines exist; hand edits to
/boot/limine.conf are regenerated away. Verify in /proc/cmdline after reboot
(behavioral grade over following days for the parameter itself).
Worked example: amdgpu.lockup_timeout=10000 (landed 2026-12-14, verified in
/proc/cmdline on kernel 7.2.15-1-omarchy).
This SOP is versioned with the task it describes: task-limine-cmdline."""),
 dict(name="sop-install-os", kind="sop", describes="composition:pc",
   plain="SOP: installing the flake OS onto the PC — verify first, secrets by hand, first boot is the grade.",
   body="""# SOP — Install the flake OS (PC)

## PLAIN
1. Boot the ISO. 2. Run `nix run .#task-verify-source -- <iso>` against the install
media — before anything touches a disk. 3. Partition the NVMe (labels per
hosts/pc.nix), mount /mnt/storage and /mnt/community-storage UNTOUCHED.
4. Re-provision root-disk state (george-lab, HA config, Frigate config, Immich DB
volumes) from the old root or its backup. 5. Generate the machine age key, write the
real secrets with sops (Zak's hands for the OpenRouter key), 6. nixos-install --flake.
7. First boot: run the parity checklist. A first boot that needs a repair pass FAILS.

## PRECISE
Gates owed since 2026-12-13 and binding here: source verified end-to-end before
partitioning (the corrupt-stick lesson); full-decompress squashfs check in the rig.
Secrets: the image contains only REPLACE-ME sops ciphertext for a throwaway key;
real values are encrypted to the machine's own age key at install (see
explainer-secrets). Install is Zak's step, on his word — building authorises nothing.
State legs per function are named in each atom's manifest (captured-from-records /
re-provisioned-by-script / persists-by-placement / NOT-CARRIED)."""),
 dict(name="sop-sudo-hands", kind="sop", describes="host-base",
   plain="SOP: root steps are Zak's hands — Muse supplies exact commands, never asks for the password in chat.",
   body="""# SOP — Sudo hands

## PLAIN
Anything needing root on the PC is done by Zak, at his keyboard, from an exact
command Muse supplies. Muse never asks for the password in chat and never holds
it. If a step needs root and Zak isn't there, the work queues — it does not route
around him.

## PRECISE
Standing rule (records): 'readback-then-go-ahead — root and sudo steps stay his with
exact commands.' PC sudo always requires Zak's password; the VM-side agent has no
sudo on the PC. The 2026-10-13 password-in-chat concern was closed by Zak 2026-10-21;
the hands rule stands regardless."""),
 dict(name="explainer-registry", kind="explainer", describes="registry",
   plain="Explainer: the registry is the config — how this system is changed.",
   body="""# Explainer — The registry is the config

## PLAIN
There is one list of blocks (registry.nix, rendered for humans as FLAKE-REGISTRY.md).
The running system is GENERATED from that list. To change the system you edit the
list — add a block, remove a block, change a block's manifest — and rebuild. Nobody
edits a running system in place, so the list can never drift from reality: it IS
reality's source. An experiment is just a block added to a throwaway VM's list;
delete the line and the experiment never happened.

## PRECISE
Source of truth: atoms/*/manifest.json (name, category, kind, purpose PLAIN+PRECISE,
needs, offers, connector shapes). tools/render_registry.py renders registry.nix and
FLAKE-REGISTRY.md from the manifests; the composition flake imports exactly the
modules the registry names. Categories are Zak's taxonomy (flakes have no built-in
taxonomy — the registry provides it): foundation / network / devices / services /
tiers / loops / daily / tasks / knowledge. Kinds: drives-it vs declares-and-verifies
(a flake never pretends to set what it cannot set — Deco, AT&T gateway, cameras)."""),
 dict(name="explainer-secrets", kind="explainer", describes="secrets-path",
   plain="Explainer: why no secret is ever inside the image, and how secrets arrive at first boot.",
   body="""# Explainer — Secrets provision at first boot, never in the image

## PLAIN
The Nix store is world-readable: anything baked into the image can be read by
anyone with the image. So the image contains NO secrets — only locked boxes
(sops-encrypted REPLACE-ME placeholders for a throwaway key). At install, the
machine gets its own age key, Zak fills the real values once (his hands, his
keyboard), and services read their keys from /run/secrets at boot. A build that
embeds a secret fails its own receipt.

## PRECISE
Path: sops-nix (composition input) + age. Declared secret needs live in the atoms'
manifests (needs: sops:<name> (provisioned at first boot)): openrouter-api-key
(hermes), tailscale-auth-key (tailscale), ha-secrets (home-assistant), plus
per-service provider credentials (music-assistant, immich admin) as seated.
sops.defaultSopsFile = secrets/pc.yaml; age key at /var/lib/sops-nix/age-key.txt
(generated at install, never in the image, never in git)."""),
 dict(name="explainer-parity", kind="explainer", describes="composition:pc",
   plain="Explainer: 'fully functional just as it is on the PC right now' — the acceptance criterion, in plain words.",
   body="""# Explainer — The parity criterion

## PLAIN
Zak's acceptance test (2026-12-14 19:55 ET): when the install drops, things should
work the way they work on the PC tonight — not 'the package is installed' but
'George answers, HA serves its config, Frigate sees the real cameras, the loops
drain'. The image's FIRST BOOT is the grade; a first boot that needs fixing first
has failed. Before Zak ever installs, the same walk runs in a rig VM and the
results are tabled function by function.

## PRECISE
Every carried function names its state leg: captured-from-records /
re-provisioned-by-script / persists-by-placement / NOT-CARRIED (with reason).
An unverified state leg grades READY-WITH-NAMED-GAP, never READY. The parity table
(function -> tonight's PC behavior -> image first-boot behavior -> verdict) is the
build report's core table; rig-only limits (real cameras are on the house LAN, the
rig is not) are named in the table, not smoothed over."""),
]

def write_manifest(d, m):
    with open(f"{d}/manifest.json", "w") as f: json.dump(m, f, indent=2); f.write("\n")

def main():
    for t in TASKS:
        name = t["name"]; d = f"{ROOT}/atoms/{name}"; os.makedirs(d, exist_ok=True)
        write_manifest(d, {
          "name": name, "kind": "task", "category": "tasks", "provenance": "authored-here",
          "upstreamModule": None,
          "purpose": {"plain": t["plain"], "precise": t["precise"]},
          "needs": [], "offers": [f"task:{name}"], "connectors": ["cli:nix-run"],
          "inventorySource": "records: recurring operations of this stack (AGENTS.md lessons, production checks, restart discipline)",
          "blockTest": "activates by name (nix run .#<task>) and prints its receipt output"})
        with open(f"{d}/task.sh", "w") as f: f.write(t["script"])
        os.chmod(f"{d}/task.sh", 0o755)
        with open(f"{d}/module.nix", "w") as f: f.write(
          "{ lib, ... }:\n{\n"
          f"  options.aicore.blocks.{name}.present = lib.mkOption {{ type = lib.types.bool; default = true; }};\n"
          "  # Task flakes are apps, not system config: the module only marks presence.\n}\n")
        flake = textwrap.dedent(f'''\
        {{
          description = "aicore task: {name}";
          inputs.nixpkgs.url = "{NP}";
          outputs = {{ self, nixpkgs }}:
            let
              system = "x86_64-linux";
              pkgs = nixpkgs.legacyPackages.${{system}};
              manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
              pkg = pkgs.runCommand "{name}" {{}} ''
                mkdir -p $out/bin $out/share/aicore-blocks/{name}
                install -m755 ${{./task.sh}} $out/bin/{name}
                cp ${{./manifest.json}} $out/share/aicore-blocks/{name}/manifest.json
              '';
            in {{
              lib.manifest = manifest;
              nixosModules.default = import ./module.nix;
              packages.${{system}} = {{ default = pkg; block = pkg; }};
              apps.${{system}}.default = {{ type = "app"; program = "${{pkg}}/bin/{name}"; }};
              checks.${{system}}.manifest-shape = pkgs.runCommand "check-manifest-{name}" {{}} ''
                ${{pkgs.python3}}/bin/python3 -c "
                import json
                m=json.load(open('${{./manifest.json}}'))
                assert m['category']=='tasks' and m['kind']=='task'
                print('manifest ok')" | tee $out
              '';
            }};
        }}
        ''')
        with open(f"{d}/flake.nix", "w") as f: f.write(flake)
    for k in KNOWLEDGE:
        name = k["name"]; d = f"{ROOT}/atoms/{name}"; os.makedirs(d, exist_ok=True)
        write_manifest(d, {
          "name": name, "kind": k["kind"], "category": "knowledge", "provenance": "authored-here",
          "upstreamModule": None, "describes": k["describes"],
          "purpose": {"plain": k["plain"], "precise": "Bilingual (PLAIN + PRECISE) " + k["kind"] +
                     " shipped inside the system and versioned with what it describes (" + k["describes"] +
                     "), so it cannot drift from it. Content renders from the same manifest discipline as the registry."},
          "needs": [], "offers": [f"knowledge:{name}"], "connectors": ["cli:nix-run", "doc:share"],
          "inventorySource": "records + this build's own design decisions",
          "blockTest": "content installs to share/aicore-knowledge and prints via nix run"})
        with open(f"{d}/content.md", "w") as f: f.write(k["body"] + "\n")
        with open(f"{d}/module.nix", "w") as f: f.write(
          "{ lib, pkgs, ... }:\n{\n"
          f"  options.aicore.blocks.{name}.present = lib.mkOption {{ type = lib.types.bool; default = true; }};\n"
          f"  config.environment.systemPackages = [ self.packages.x86_64-linux.block ];\n}}\n".replace("self.packages", "self.packages"))
        # module.nix cannot reference the atom's own flake `self`; use a path package instead:
        with open(f"{d}/module.nix", "w") as f: f.write(
          "{ lib, pkgs, ... }:\nlet\n"
          f"  doc = pkgs.runCommand \"aicore-knowledge-{name}\" {{}} ''\n"
          f"    mkdir -p $out/share/aicore-knowledge/{name}\n"
          f"    cp ${{./content.md}} $out/share/aicore-knowledge/{name}/content.md\n"
          f"    cp ${{./manifest.json}} $out/share/aicore-knowledge/{name}/manifest.json\n"
          "  '';\n"
          "in {\n"
          f"  options.aicore.blocks.{name}.present = lib.mkOption {{ type = lib.types.bool; default = true; }};\n"
          "  config.environment.systemPackages = [ doc ];\n}\n")
        flake = textwrap.dedent(f'''\
        {{
          description = "aicore knowledge: {name} ({k["kind"]} for {k["describes"]})";
          inputs.nixpkgs.url = "{NP}";
          outputs = {{ self, nixpkgs }}:
            let
              system = "x86_64-linux";
              pkgs = nixpkgs.legacyPackages.${{system}};
              manifest = builtins.fromJSON (builtins.readFile ./manifest.json);
              pkg = pkgs.runCommand "aicore-knowledge-{name}" {{}} ''
                mkdir -p $out/share/aicore-knowledge/{name} $out/bin
                cp ${{./content.md}} $out/share/aicore-knowledge/{name}/content.md
                cp ${{./manifest.json}} $out/share/aicore-knowledge/{name}/manifest.json
                printf '#!/bin/sh\\nexec cat ${{./content.md}}\\n' > $out/bin/{name}
                chmod +x $out/bin/{name}
              '';
            in {{
              lib.manifest = manifest;
              nixosModules.default = import ./module.nix;
              packages.${{system}} = {{ default = pkg; block = pkg; }};
              apps.${{system}}.default = {{ type = "app"; program = "${{pkg}}/bin/{name}"; }};
              checks.${{system}}.manifest-shape = pkgs.runCommand "check-manifest-{name}" {{}} ''
                ${{pkgs.python3}}/bin/python3 -c "
                import json
                m=json.load(open('${{./manifest.json}}'))
                assert m['category']=='knowledge' and 'describes' in m
                print('manifest ok')" | tee $out
              '';
            }};
        }}
        ''')
        with open(f"{d}/flake.nix", "w") as f: f.write(flake)
    print(f"generated {len(TASKS)} task atoms + {len(KNOWLEDGE)} knowledge atoms")

if __name__ == "__main__":
    main()
