# AI Core payload - staged binaries/data (rebuild 2026-12-08)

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
