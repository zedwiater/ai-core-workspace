#!/usr/bin/env python3
"""Render registry.nix + FLAKE-REGISTRY.md FROM the atom manifests on disk.
Single source of truth: atoms/*/manifest.json. The registry is generated,
never hand-maintained — edit a manifest, re-render, rebuild."""
import json, os
from collections import OrderedDict

ROOT = os.path.expanduser("~/workspace/ai-core-flakes")
ORDER = ["foundation", "network", "devices", "services", "tiers", "loops",
         "daily", "tasks", "knowledge"]
TITLES = {
 "foundation": "Foundation — the floor",
 "network": "Network & paths",
 "devices": "Devices",
 "services": "Services",
 "tiers": "Tiers & models",
 "loops": "Loops",
 "daily": "Daily apps",
 "tasks": "Tasks — named operations (nix run .#<task>)",
 "knowledge": "Knowledge — SOPs & explainers",
}

def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("${", "\\${")

def main():
    mans = []
    adir = os.path.join(ROOT, "atoms")
    for d in sorted(os.listdir(adir)):
        mp = os.path.join(adir, d, "manifest.json")
        if os.path.exists(mp):
            mans.append(json.load(open(mp)))
    by_cat = OrderedDict((c, []) for c in ORDER)
    for m in mans:
        by_cat.setdefault(m["category"], []).append(m)
    # registry.nix
    lines = [
        "# THE REGISTRY IS THE CONFIG — generated from atoms/*/manifest.json by",
        "# tools/render_registry.py. Do not hand-edit; edit a manifest and re-render.",
        "# Zak (2026-12-14): 'I don't want to scour an OS for configs anymore.'",
        "# This list is the system's table of contents. The base is generated from",
        "# it; experiments are entries in a host's composition list, removed by",
        "# deleting the entry — the base cannot be contaminated.",
        "{",
        "  atoms = [",
    ]
    for c in ORDER:
        for m in by_cat.get(c, []):
            lines.append(
                f'    {{ name = "{m["name"]}"; category = "{c}"; kind = "{m["kind"]}"; '
                f'purpose = "{esc(m["purpose"]["plain"])}"; }}')
    lines.append("  ];")
    lines.append('  hosts = [ "pc" "vm" ];')
    lines.append("}")
    with open(os.path.join(ROOT, "registry.nix"), "w") as f:
        f.write("\n".join(lines) + "\n")
    # FLAKE-REGISTRY.md, grouped by category with counts
    md = [
        "# The Flake Registry — the system's table of contents",
        "",
        "Zak's rule (2026-12-14): *\"I don't want to scour an OS for configs anymore.\"*",
        "So this list **is** the config. The base is generated from it; adjustments happen",
        "by editing a manifest (or this list's source data) and regenerating — never by",
        "editing a running system. An **experiment** is a flake added to a VM's composition;",
        "delete it from the list and the base is exactly as it was.",
        "",
        "**Kinds:** *drives-it* = the flake sets the state. *declares-and-verifies* = the",
        "state lives somewhere a flake cannot reach (the Deco router, the AT&T gateway, a",
        "physical camera); the flake declares what should be true, checks it, and drift",
        "lands as a delta. *task* = a named operation (`nix run .#<name>`). *sop* /",
        "*explainer* = knowledge shipped inside the system, versioned with what it describes.",
        "",
        f"**{len(mans)} blocks total**, in {sum(1 for c in ORDER if by_cat.get(c))} categories:",
        "",
    ]
    for c in ORDER:
        items = by_cat.get(c, [])
        if not items:
            continue
        md.append(f"## {TITLES[c]} ({len(items)})")
        md.append("")
        md.append("| Block | Kind | What it is |")
        md.append("|-------|------|------------|")
        for m in items:
            md.append(f"| **{m['name']}** | {m['kind']} | {m['purpose']['plain']} |")
        md.append("")
    # ---- layouts: saved compositions as first-class registry objects ----
    layouts = json.load(open(os.path.join(ROOT, "layouts", "layouts.json")))["layouts"]
    os.makedirs(os.path.join(ROOT, "layouts"), exist_ok=True)
    with open(os.path.join(ROOT, "layouts.nix"), "w") as f:
        f.write("# Generated from layouts/layouts.json by render_registry.py.\n{\n  layouts = [\n")
        for L in layouts:
            f.write(f'    {{ name = "{L["name"]}"; purpose = "{esc(L["purpose"])}"; }}\n')
        f.write("  ];\n}\n")
    for L in layouts:
        # Every layout gets a module, standard included: environment.etc
        # text is a lines type and CONCATENATES across modules (graded bug
        # 2026-12-14: the marker read "standard deep-work"), so exactly one
        # module in any composition may define the marker — the layout's.
        mod = ["# Generated from layouts/layouts.json — do not hand-edit.",
               "{ lib, ... }:", "{"]
        if L["name"] == "standard":
            mod.append(f'  environment.etc."aicore/layout".text = "{L["name"]}\\n";')
            mod.append("}")
            with open(os.path.join(ROOT, "layouts", "standard.nix"), "w") as f:
                f.write("\n".join(mod) + "\n")
            continue
        mod.append(f'  environment.etc."aicore/layout".text = "{L["name"]}\\n";')
        # NOTE (graded 2026-12-14): enable=false alone does NOT unplug user
        # units — NixOS still emits their wants links. wantedBy is forced
        # empty as well: the pieces stay in the store (the closet), they are
        # just not in the room.
        if L["downUserServices"]:
            names = " ".join(f'"{s}"' for s in L["downUserServices"])
            mod.append(f"  systemd.user.services = lib.genAttrs [ {names} ] (_: {{ enable = lib.mkForce false; wantedBy = lib.mkForce []; }});")
        if L["downSystemServices"]:
            names = " ".join(f'"{s}"' for s in L["downSystemServices"])
            mod.append(f"  systemd.services = lib.genAttrs [ {names} ] (_: {{ enable = lib.mkForce false; wantedBy = lib.mkForce []; }});")
        if L["downTimers"]:
            names = " ".join(f'"{s}"' for s in L["downTimers"])
            mod.append(f"  systemd.user.timers = lib.genAttrs [ {names} ] (_: {{ enable = lib.mkForce false; wantedBy = lib.mkForce []; }});")
        if L["containers"] != "all":
            names = " ".join(f'"{s}"' for s in L["containers"])
            mod.append(f"  aicore.activeContainers = lib.mkForce [ {names} ];")
        mod.append("}")
        with open(os.path.join(ROOT, "layouts", f'{L["name"]}.nix'), "w") as f:
            f.write("\n".join(mod) + "\n")
    md += [
        "",
        "## Layouts — saved compositions (the furniture property)",
        "",
        "A layout is a saved composition: the standard layout plus occasion layouts,",
        "each a first-class registry object. Switching is a registry operation —",
        "`nix run .#task-layout -- <name>` activates that layout's generation;",
        "`-- standard` puts the furniture back. Frigate is in every layout.",
        "",
        "| Layout | What it's for |",
        "|--------|---------------|",
    ]
    for L in layouts:
        md.append(f"| **{L['name']}** | {L['purpose']} |")
    md += [
        "",
        "Precise definitions, needs/offers and connector shapes live in each atom's",
        "`manifest.json` — the block surface: compatibility is enforced by connector",
        "shape, the way Scratch enforces it by block shape.",
    ]
    with open(os.path.join(ROOT, "FLAKE-REGISTRY.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    counts = {c: len(by_cat.get(c, [])) for c in ORDER if by_cat.get(c)}
    print(f"registry rendered: {len(mans)} atoms; per-category {counts}")

if __name__ == "__main__":
    main()
