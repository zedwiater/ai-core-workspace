#!/usr/bin/env python3
"""Registry <-> manifests consistency: the registry is generated from the
manifests' discipline — every registry entry must have an atom on disk with a
matching manifest, and every atom on disk must be in the registry.
Usage: check_registry.py <tree-root>"""
import json, os, re, sys

root = sys.argv[1]
reg = open(os.path.join(root, "registry.nix")).read()
names = re.findall(r'\{\s*name = "([^"]+)";', reg)
atoms_dir = os.path.join(root, "atoms")
on_disk = sorted(d for d in os.listdir(atoms_dir)
                 if os.path.isdir(os.path.join(atoms_dir, d)))
errors = []
for n in names:
    mp = os.path.join(atoms_dir, n, "manifest.json")
    if not os.path.exists(mp):
        errors.append(f"registry entry {n}: no manifest.json")
        continue
    m = json.load(open(mp))
    if m["name"] != n:
        errors.append(f"{n}: manifest name is {m['name']}")
    for f in ("flake.nix", "module.nix"):
        if not os.path.exists(os.path.join(atoms_dir, n, f)):
            errors.append(f"{n}: missing {f}")
for d in on_disk:
    if d not in names:
        errors.append(f"atom {d} on disk but not in registry")
if errors:
    print("REGISTRY CHECK FAILED")
    [print(" -", e) for e in errors]
    sys.exit(1)
print(f"registry ok: {len(names)} atoms, manifests and registry agree")
