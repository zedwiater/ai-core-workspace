#!/usr/bin/env python3
"""explain.py — `aicore explain` on this PC (spec S4).

PLAIN: ask about a function, a card, or a glossary term and get the
same block the Herdr config panes show - plain explanation first, the
exact pipe/command second, and the receipt to check it worked third.
Lookup order: registry cards -> GLOSSARY terms -> the CLI segment's
lexical corpus index (labeled lexical when it answers) -> honest
soft-fail. It reads files directly and never calls the web service -
the explainer's design case is the dashboard being down.

Usage: aicore-explain <name | term | plain question>
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import config_pane

STOP = set("the a an of to in on for and or is it this that with".split())


def tokens(s):
    return {t for t in re.findall(r"[a-z0-9_]+", (s or "").lower())
            if t not in STOP and len(t) > 1}


def score_card(q_tokens, q_raw, card):
    name = card.get("name", "")
    s = 0
    if q_raw == name.lower():
        s += 100
    elif q_raw and q_raw in name.lower():
        s += 40
    hay = tokens(name + " " + card.get("group", "") + " " +
                 card.get("function", "") + " " + card.get("explainer", ""))
    s += 6 * len(q_tokens & hay)
    return s


def explain_card(card, stamp):
    lines = []
    lines.append(f"{card.get('name')} - {card.get('group', '')}")
    lines.append("")
    lines.append("What it is:")
    lines.append(card.get("explainer") or card.get("function", ""))
    lines.append("")
    lines.append(f"The pipe: {card.get('path', '?')}  (door: "
                 f"{card.get('door') or '-'})")
    lines.append(f"How to modify or fix it: {card.get('fix', '')}")
    lines.append("")
    lines.append(f"Check it worked: the state read for this card is its "
                 f"path - on the machine that hosts it: test -e "
                 f"{card.get('path', '?')} - and its live state renders in "
                 f"the Pipes & Loops tab of this window.")
    if stamp.get("live"):
        lines.append(f"Source: registry card \"{card.get('name')}\", from "
                     f"this PC's registry.json read directly "
                     f"({stamp.get('cards', '?')} cards, generated "
                     f"{stamp.get('generated', '?')}).")
    else:
        lines.append(f"Source: registry card \"{card.get('name')}\", shipped "
                     f"payload ({stamp.get('cards', '?')} cards, fetched "
                     f"{stamp.get('fetched_at', '?')}).")
    return "\n".join(lines)


def main():
    query = " ".join(sys.argv[1:]).strip()
    if not query:
        print("usage: aicore-explain <name | term | plain question>")
        return 2
    q_raw = query.lower()
    q_tokens = tokens(query)
    cards, stamp = common.registry()

    card_scores = sorted(((score_card(q_tokens, q_raw, c), c) for c in cards),
                         key=lambda x: -x[0])
    best_card, best_score = (card_scores[0][1], card_scores[0][0]) \
        if card_scores else (None, 0)

    term_hit = None
    for term, plain, precise in common.glossary_terms():
        tl = term.lower()
        if q_raw == tl or (q_raw and q_raw in tl) or \
                (q_tokens and q_tokens <= tokens(term)):
            term_hit = (term, plain, precise)
            break

    if term_hit and best_score < 40:
        term, plain, precise = term_hit
        print(f"{term} - a stack term (GLOSSARY.md, the single source of "
              f"truth for terms)")
        print("")
        print(f"PLAIN: {plain}")
        print(f"PRECISE: {precise}")
        print("")
        print("Source: GLOSSARY.md shipped in this harness's payload - "
              "terms are used exactly as defined there.")
        return 0

    if best_card is not None and best_score >= 12:
        print(explain_card(best_card, stamp))
        return 0

    # Corpus index fallback (lexical, labeled) via the CLI segment state.
    idx = os.path.join(common.CLI_STATE, "index.json")
    if os.path.exists(idx):
        try:
            sys.path.insert(0, os.path.join(common.CLI_PREFIX, "cli"))
            import cli_index
            hits = cli_index.search(idx, query, 3)
            if hits:
                print("No card or glossary term matches directly. The "
                      "closest corpus text (lexical index - word matching, "
                      "not a model):")
                print("")
                for h in hits:
                    print(f"- {h}")
                print("")
                print("Source: the guidance corpus index in "
                      f"{common.CLI_STATE} (lexical-tfidf).")
                return 0
        except Exception:
            pass

    print(f"Not in the map: nothing on this machine answers '{query}' from "
          f"the registry, the GLOSSARY, or the corpus index.")
    if best_card is not None and best_score > 0:
        print(f"Closest card: {best_card.get('name')} - try: "
              f"aicore-explain {best_card.get('name')}")
    print("That's an honest miss, not a guess dressed up - the full card "
          "list is in the Pipes & Loops tab.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
