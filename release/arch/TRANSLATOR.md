# TRANSLATOR — Arch track, in plain language

## Plain layer

This is the version of the AI operating system built on Arch Linux, using Omarchy — the polished Arch setup Zak's own PC already runs — as the donor. We took seven specific ideas from Omarchy (it's MIT-licensed, so this is a legal fork with credit kept, under our own name), threw out the parts of its software bundle that none of AI Core's 104 registered functions ever use — on Zak's PC that was 1,041 of 1,284 installed packages flagged as candidates — and proved the result in a throwaway virtual machine: a fresh Arch system that woke up, measured itself honestly (small machine, no AI models, so it promised only the script floor and said so), answered three everyday questions in under a millisecond each, and served the AI Core dashboard. The one piece that didn't come over is the dashboard's control backend, because it reaches into a house module holding a private token — that stays home, and the release notes say so.

## Plain → code mapping

| Plain words | Code / artifact |
|---|---|
| "The donor distro" | Omarchy (MIT), pinned; Arch cloud image 20261201.633489 for the guest proof |
| "The seven stolen ideas" | Worktree `release/arch/STEAL-LIST.md` (installer flow, Quickshell design, agent launchers, crash hook, skills, update door, local-AI recipe contract) |
| "Throw out what nothing uses" | Strip pass: PC `pacman -Q` classified against `registry.json` by `release/common/strip-classify.py` → data in `release/arch/strip-classification.csv`. Payload binaries the specs name (today: Herdr, the CLI window host) are on `release/common/protected-payload.txt` and can never be classified as throw-outs — the Dec-4 audit caught the old one-off heuristic calling Herdr bloat because no registry card covered it; it has a card now too |
| "The layer's shopping list, in Arch words" | `release/arch/manifest.pacman.txt` (Debian names in parentheses) |
| "Fast install or fresh pull" | `release/arch/payload/select-payload-mode.sh` — bundled (pinned, offline) vs net puller (compile on-machine, hash-checked, bundled fallback) |
| "The machine measures itself and promises honestly" | Greeter unit runs `census.py`; guest result: seats unavailable → script floor, audio limited, web available |
| "Everyday questions answered fast" | Floor battery: 3 deterministic asks, 0.0 ms each (proposed bar: ≤1 s — PROPOSED, not ratified) |
| "The dashboard on screen" | GET / → 200, "AI Core — System Dashboard" (client served headless in-guest) |
| "The piece that stayed home" | `serve.py` backend → `control.py` → `george_lights` (Home Assistant token) — not shipped to the guest, by design |
| "The locked doors stay visible" | `release/arch/hooks/privilege-policy.md` — owner's sudo hand + red pen, held-but-visible |
| "The guest's fence" | In-guest iptables: only the agent channel (10.0.2.2:22299) may reach the host; LAN and Tailscale ranges dropped; public internet open — all four probes receipted in RELEASE.md |

## Reality refresh (2026-12-03)

The Arch track inherits the reality-refresh default from the common layer: `release/common/aicore-layer/libexec/reality.py` + `aicore-reality.service` / `aicore-reality.timer` install with the layer, so every surface that states a seat or tier fact derives it from the compiled record instead of install-time language. See `release/common/TRANSLATOR.md`.
