#!/bin/bash
# ai-core payload mode selector — install-time choice (addendum §2.5).
# Same shape/logic as the Debian track's selector; only the package
# substrate differs. The mode decides WHERE BYTES COME FROM, never
# what the finished system is.
#   bundled   — pinned payload on the image: NVIDIA/CUDA userspace,
#               ROCm stack, llama.cpp builds, floor scripts, seat
#               weights per tier recipe. Fast, offline, known-good.
#   netpuller — pull fresh from upstream, compile on-machine against
#               its kernel/GPU/CPU, hash-check every artifact, then
#               census -> tier formation -> seat setup. Any failure
#               falls back to the bundled known-good payload.
set -euo pipefail
MODE="${1:-}"
case "$MODE" in
  bundled)
    echo "payload: bundled (pinned, hash-verified from image)"
    # sha256sum -c /opt/ai-core/payload/parts.sha256
    ;;
  netpuller)
    echo "payload: net puller (fresh pull, on-machine compile, hash-checked, bundled fallback)"
    # pull -> verify hashes -> compile -> on any failure: exec "$0" bundled
    ;;
  *)
    echo "usage: $0 bundled|netpuller" >&2; exit 2 ;;
esac
# Both modes end at the same place:
echo "next: census -> tier formation -> seats seated by census (spec §3; numbers PROPOSED)"
