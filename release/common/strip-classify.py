#!/usr/bin/env python3
"""Arch-track strip classifier — the durable form of the Dec-3 strip
pass heuristic (release/arch/TRANSLATOR.md; method in the Arch
RELEASE.md). A package is classified, in this order:

  1. PROTECTED  — named in protected-payload.txt (this directory):
     verdict keep, and it can never fall through to strip-candidate.
     Added 2026-12-04 after the gap-coverage audit (B-7/U2) found the
     heuristic classifying Herdr — the CLI window host, a spec-named
     payload binary — as bloat because no registry card covered it.
  2. BASE       — named in strip-base-system.txt: the base-system
     substrate set (kernel/systemd/pacman/network), recovered from
     the original run's keep rows.
  3. REGISTRY   — the package name is a registry card name, or a
     >=4-char token of the package name appears in some card's
     function text: keep, citing an example card.
  4. Otherwise: strip-candidate (name-based heuristic).

This is a red-pen evidence base, NOT an automated removal list —
nothing is removed by this script. Limits (unchanged from the
original method): a package used through a differently-named
binary/library is misclassified as strip; a name collision can
misclassify as keep.

Usage:
  strip-classify.py [--pacman-file F] [--registry F] [--out F]
Defaults: live `pacman -Q`, ~/george-lab/dashboard/registry.json,
stdout. The protected list and base set are read from this script's
own directory.
"""
import argparse, csv, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_names(path):
    names = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            names.append(line.split()[0])
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pacman-file",
                    help="file with `pacman -Q` output (default: run pacman -Q)")
    ap.add_argument("--registry",
                    default=os.path.expanduser("~/george-lab/dashboard/registry.json"))
    ap.add_argument("--out", help="CSV output path (default: stdout)")
    a = ap.parse_args()

    protected = set(load_names(os.path.join(HERE, "protected-payload.txt")))
    base = set(load_names(os.path.join(HERE, "strip-base-system.txt")))

    if a.pacman_file:
        raw = open(a.pacman_file).read()
    else:
        raw = subprocess.run(["pacman", "-Q"], capture_output=True,
                             text=True, check=True).stdout
    pkgs = []
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            pkgs.append((parts[0], parts[1]))

    reg = json.load(open(a.registry))
    cards = reg["cards"]
    card_names = {c["name"] for c in cards}
    functions = [(c["name"], (c.get("function") or "").lower()) for c in cards]

    def registry_hit(pkg):
        if pkg in card_names:
            return f"registry card named {pkg}"
        tokens = [t for t in re.split(r"[^a-z0-9]+", pkg.lower()) if len(t) >= 4]
        if len(pkg) >= 4:
            tokens.append(pkg.lower())
        for tok in tokens:
            for cname, fn in functions:
                if tok in fn:
                    return f"registry function references name token - e.g. card {cname}"
        return None

    rows = []
    counts = {"keep": 0, "strip-candidate": 0}
    for name, ver in pkgs:
        if name in protected:
            verdict, reason = "keep", ("protected payload (protected-payload.txt) - "
                                       "spec-named payload, never strip-classified")
        elif name in base:
            verdict, reason = "keep", "base-system substrate (kernel/systemd/pacman/network)"
        else:
            hit = registry_hit(name)
            if hit:
                verdict, reason = "keep", hit
            else:
                verdict, reason = ("strip-candidate",
                                   "no registry card references this package name "
                                   "(name-based heuristic)")
        counts[verdict] += 1
        rows.append({"package": name, "version": ver, "verdict": verdict,
                     "reason": reason})

    out = open(a.out, "w", newline="") if a.out else sys.stdout
    w = csv.DictWriter(out, fieldnames=["package", "version", "verdict", "reason"])
    w.writeheader()
    w.writerows(rows)
    if a.out:
        out.close()
    print(f"classified {len(rows)} packages: {counts['keep']} keep / "
          f"{counts['strip-candidate']} strip-candidate", file=sys.stderr)


if __name__ == "__main__":
    main()
