# Explainer — The registry is the config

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
(a flake never pretends to set what it cannot set — Deco, AT&T gateway, cameras).
