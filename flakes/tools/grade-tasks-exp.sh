#!/bin/sh
# Grade (a) the limine task flake by named activation against a scratch root
# (NEVER the production boot config) and (b) the experiment cycle.
export NIX_CONFIG="experimental-features = nix-command flakes
sandbox = false"
cd /src || exit 1
exec > grading/tasks-exp.log 2>&1
echo "=== task grade: task-limine-cmdline (scratch root) ==="
rm -rf /tmp/limine-test && mkdir -p /tmp/limine-test/etc/default /tmp/limine-test/boot /tmp/limine-test/bin
printf 'KERNEL_CMDLINE[default]="quiet splash"\n' > /tmp/limine-test/etc/default/limine
cat > /tmp/limine-test/bin/limine-mkinitcpio <<'STUB'
#!/bin/sh
# Stub mirroring the real tool's contract: regenerate boot/limine.conf from
# /etc/default/limine under the target root.
ROOT="$(dirname "$(dirname "$0")")"
out="$ROOT/boot/limine.conf"
: > "$out"
while IFS= read -r line; do
  case "$line" in
    KERNEL_CMDLINE*) echo "$line" >> "$out" ;;
  esac
done < "$ROOT/etc/default/limine"
echo "stub limine-mkinitcpio: regenerated $out"
STUB
chmod +x /tmp/limine-test/bin/limine-mkinitcpio
PATH="/tmp/limine-test/bin:$PATH" nix run .#task-limine-cmdline -- amdgpu.lockup_timeout=10000 /tmp/limine-test
echo "--- scratch /boot/limine.conf after ---"
cat /tmp/limine-test/boot/limine.conf
echo "=== task grade: explainer-secrets by name ==="
nix run .#explainer-secrets | head -6
echo "=== experiment cycle ==="
sh tools/experiment-cycle.sh
echo "=== tasks-exp done ==="
