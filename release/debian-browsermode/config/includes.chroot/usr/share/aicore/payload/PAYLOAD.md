# AI Core payload - staged binaries/data (rebuild 2026-12-08; browsermode3 additions 2026-12-09)

These files are staged into the build tree at build time (they are
NOT in git: two are large, one is live house data). Sources and
sha256 for this build:

| file (in image) | source | sha256 |
|---|---|---|
| /usr/bin/herdr | PC /usr/bin/herdr - pinned v0.9.5, the PC-reference build (upstream's release asset is a different build and is NOT used) | 0523d5773df6452b8e990134d5cc48105f9e6176329567633ab8aefc32ad79b8 |
| /usr/share/aicore/payload/registry.json | PC ~/george-lab/dashboard/registry.json (106 cards, post registry pass + herdr card) | a88cff5ebaa39fd10c90fcd1b5fec2a4d1adc616143f62bac39f492f432af50f |
| /usr/share/aicore/payload/GLOSSARY.md | harness payload copy (PC ~/aicore-harness/payload/GLOSSARY.md) | 13b4b61ad8ac3250df9897cc9bee30d8c5241ec5973a1c157def701a17b11477 |
| /usr/share/aicore/harness/{common,config_pane,explain}.py | PC ~/aicore-harness/harness/ (the laptop-proven explainer) | see rebuild record |

Staging path: PC staging dir -> gzip+base64 chunks over the
vm_helper agent channel -> sha256-verified in the guest -> placed
under config/includes.chroot. Spec basis: CLI spec S9.8 (registry +
GLOSSARY ship with the corpus) and the protected-payload list
(herdr is strip-protected).

## Browsermode3 additions (2026-12-09)

| file (in image) | source | sha256 |
|---|---|---|
| /usr/share/aicore/seat/model.gguf | Qwen/Qwen2.5-0.5B-Instruct-GGUF (HuggingFace), qwen2.5-0.5b-instruct-q4_k_m.gguf, 491,400,032 B — the always-seat weights (~0.5B instruct, Q4_K_M; sized for a CPU-only 8 GB machine) | 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db |
| /usr/share/aicore/seat/llama-cli, llama-server + lib/*.so* | llama.cpp built IN the LAB guest (Debian trixie) from ggml-org/llama.cpp commit 149f5641b931aaf33697d70f9abc90c3e5300247 — the same commit as the PC's build. The PC's own binaries were NOT staged: they require GLIBC_2.43 (Arch) and trixie ships glibc 2.41, so they cannot run in-image; the guest build is the honest equivalent. CPU-only (GGML_VULKAN=OFF, LLAMA_CURL=OFF) | llama-cli a80e2ec4a823c111b6284043d0993672926d12c831568fe8650fa4a249b31a72; llama-server 5d79fe0173b114f717a55300104e6a4de7970e23fb140ca0ab45f8bae76bb1fb; llama-completion a8ed679d3ea15f034715225b54ab667565d0ba1fd938b2896fd16ccd0f488a6c; 21 libs under seat/lib (incl. libllama-completion-impl.so 143c2dcc6e7a9fc26963e08ce6dfe561b81f024cee76d7993d637217f64f4230) |
| /usr/bin/tailscale, /usr/sbin/tailscaled | Official Tailscale static release tailscale_1.106.4_amd64.tgz (pkgs.tailscale.com/stable; Debian trixie main carries no tailscale package) — tgz sha256 b2ed0c7b6109669d690ceef57e9112a0fc24f45c5cafacdc2ae999a91d1050f1 | tailscale b96607410afcb8e8d24d03ae98ab34202879955e5b6742f08db590d73d0a6f88; tailscaled cd3b87de81ef21bc312c0ea16339264593e1f6671df45ddd0e31b82d6c54d6b0 (extracted from the pinned tgz) |
