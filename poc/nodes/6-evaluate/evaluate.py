"""Measure a finished piece against the person's memory: lexicon, grammar, AI-isms."""

import json
import re

import textkit


def ai_vocabulary():
    catalog = (textkit.node_dir("ai-isms") / "catalog.md").read_text()
    line = next(l for l in catalog.splitlines() if l.startswith("13."))
    return [w.strip() for w in line.split(":**", 1)[1].split(",") if w.strip()]


def copied(text, take, n=4):
    """Runs of n or more words the piece shares with the take, longest first, and the
    share of the piece's words they cover."""
    tw = textkit.words(re.sub(r"\[[^\]]*\]", " ", take))  # timestamps and audio events
    pw = textkit.words(text)
    grams = {tuple(tw[i:i + n]) for i in range(len(tw) - n + 1)}
    hit = [False] * len(pw)
    for i in range(len(pw) - n + 1):
        if tuple(pw[i:i + n]) in grams:
            hit[i:i + n] = [True] * n
    runs, start = [], None
    for i, h in enumerate(hit + [False]):
        if h and start is None:
            start = i
        elif not h and start is not None:
            runs.append(" ".join(pw[start:i]))
            start = None
    return (sum(hit) / len(pw) if pw else 0), sorted(runs, key=lambda r: -len(r.split()))


def report(person, text, spoken_take=None):
    lexicon = textkit.node_code("lexicon", "profile.py")
    grammar = textkit.node_code("grammar", "profile.py")
    lex = json.loads(textkit.read_memory(person, "lexicon.json"))
    gram = json.loads(textkit.read_memory(person, "grammar.json"))

    cov = lexicon.coverage(text, lex)
    tiers = ", ".join(f"tier {t}: {pct}%" for t, pct in cov["by_tier"].items())
    outside = ", ".join(f"{w} ×{c}" if c > 1 else w for w, c in cov["outside"]) or "none"

    low = text.lower()
    vocab = [w for w in ai_vocabulary() if re.search(rf"\b{re.escape(w.lower())}", low)]
    dashes = text.count("—")
    markup = {
        "title or heading lines": len(re.findall(r"^#+\s", text, re.M)),
        "bold or italic spans": len(re.findall(r"(\*\*|__)\S.*?\1|(?<![\w*])[*_]\S[^*_\n]*?[*_](?![\w*])", text)),
        "markdown links": len(re.findall(r"\[[^\]]+\]\([^)]+\)", text)),
    }

    speech = []
    if spoken_take:
        share, runs = copied(text, spoken_take)
        speech = ["", "## Copied from the spoken take",
                  f"- {share:.0%} of the piece is in runs of 4+ words taken from the take",
                  *(f'- "{r}"' for r in runs)]

    return "\n".join([
        "## Lexicon",
        f"- {cov['words']} words · in the person's lexicon: {tiers} · outside: {cov['outside_pct']}%",
        f"- Words outside the lexicon: {outside}",
        "",
        "## Grammar: biggest gaps",
        grammar.compare(gram, grammar.profile_text(text)),
        "",
        "## AI-isms the code can see",
        f"- Em dashes: {dashes}",
        f"- Catalog vocabulary present: {', '.join(vocab) or 'none'}",
        "",
        "## Markup",
        *(f"- {name}: {n}" for name, n in markup.items()),
        *speech,
    ])
