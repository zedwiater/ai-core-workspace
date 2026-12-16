#!/bin/sh
# Boot the ISO in the rig container with an SSH host-forward on 2223.
Q=$(ls -d /nix/store/*qemu-*/bin/qemu-system-x86_64 2>/dev/null | head -1)
echo "qemu: $Q"
nohup "$Q" -m 4096 -smp 2 \
  -cdrom /src/aicore-flake-os-20261214.iso -boot d \
  -display none -serial file:/tmp/iso-serial2.log -monitor none \
  -netdev user,id=n0,hostfwd=tcp::2223-:22 -device virtio-net-pci,netdev=n0 \
  > /tmp/iso-qemu2.log 2>&1 &
echo "iso booting (pid $!)"
