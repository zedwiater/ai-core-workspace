#!/usr/bin/env python3
"""config_pane.py — one registry card, rendered in the owner's order (spec S9.3).

PLAIN: understanding before fields. (1) the plain explainer, (2) the SOP
links as path + open command, (3) meaning / function / how to modify or
fix — verbatim from the card, (4) only then the editable surface. In
this v1 the pane is READ-ONLY and says so in a sentence: edits run
through the change-safety machinery on the PC dashboard. A pane that
cannot offer a legitimate edit offers the explainer + SOPs only — that
is a complete pane, not a broken one (spec S9.3).

Usage: config_pane.py <card name or 1-based index>
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common


def find_card(query, cards):
    q = str(query).strip()
    if q.isdigit():
        i = int(q) - 1
        return cards[i] if 0 <= i < len(cards) else None
    low = q.lower()
    for c in cards:
        if c.get("name", "").lower() == low:
            return c
    for c in cards:
        if low in c.get("name", "").lower():
            return c
    return None


def render(card, stamp):
    out = []
    out.append(f"== {card.get('name')} - {card.get('group', '')} ==")
    out.append("")
    out.append("1 - WHAT IT IS")
    expl = (card.get("explainer") or "").strip()
    if expl:
        out.append(expl)
    else:
        out.append("(No plain explainer on this card yet - the function text "
                   "in section 3 is the precise layer, verbatim.)")
    out.append("")
    out.append("2 - SOP LINKS")
    sop = card.get("sop")
    if sop:
        out.append(f"{sop.get('title', '(untitled SOP)')}")
        out.append(f"Path (on this machine / in the repo): "
                   f"{sop.get('path', '?')}")
        out.append(f"Open it:  less {sop.get('path', '')}")
        if sop.get("join"):
            out.append(f"Join strength: {sop['join']}")
    elif card.get("explainer_only"):
        out.append("Explainer only - no SOP is linked to this card; the "
                   "explainer above is its whole written surface.")
    else:
        out.append("No SOP linked to this card yet.")
    out.append("")
    out.append("3 - MEANING / FUNCTION / HOW TO MODIFY OR FIX")
    out.append(f"Function: {card.get('function', '')}")
    out.append(f"Door: {card.get('door') or '-'}")
    out.append(f"Fix: {card.get('fix', '')}")
    out.append("")
    out.append("4 - EDITING")
    out.append("Read-only in this v1 pane. Edits run through the change-safety "
               "machinery (snapshot -> ledger -> verify -> auto-revert) on "
               "this machine's dashboard (http://127.0.0.1:8099); this pane "
               "never writes the registry.")
    out.append(f"Path: {card.get('path', '?')}  -  kind: {card.get('kind', '?')}")
    if stamp:
        if stamp.get("live"):
            out.append(f"Card source: this PC's registry.json, read "
                       f"directly ({stamp.get('cards', '?')} cards, "
                       f"generated {stamp.get('generated', '?')}).")
        else:
            out.append(f"Card source: registry shipped with this harness "
                       f"({stamp.get('cards', '?')} cards, fetched "
                       f"{stamp.get('fetched_at', '?')}).")
    return "\n".join(out)


def main():
    if len(sys.argv) < 2:
        print("usage: config_pane.py <card name or index>")
        return 2
    cards, stamp = common.registry()
    card = find_card(" ".join(sys.argv[1:]), cards)
    if card is None:
        print(f"No card matches '{' '.join(sys.argv[1:])}'. "
              f"See the Pipes & Loops tab for the full list.")
        return 1
    print(render(card, stamp))
    if sys.stdin.isatty():
        try:
            input("\n- end of card - press Enter to close this pane view - ")
        except EOFError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
