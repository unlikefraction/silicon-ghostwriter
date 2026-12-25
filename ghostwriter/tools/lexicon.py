"""Surface lexicon: every word the person used, with counts, tiers and dates.

usage: .venv/bin/python tools/lexicon.py --character <id>    writes lexicon.json and lexicon.md in that character's folder
"""

import json
from collections import Counter

import textkit

TIER_NAMES = {
    1: "Tier 1: own words, last 3 months",
    2: "Tier 2: inspirations",
    3: "Tier 3: pieces they're proud of",
    4: "Tier 4: own words, 3 to 12 months ago",
}


def profile(person):
    entries, total, phrases_in = {}, 0, []
    for s in person["sources"]:
        ws = textkit.words(s["plain"])
        total += len(ws)
        phrases_in += ws
        for w in ws:
            e = entries.setdefault(w, {"count": 0, "tiers": Counter(), "first": s["date"], "last": s["date"]})
            e["count"] += 1
            e["tiers"][s["tier"]] += 1
            e["first"] = min(e["first"], s["date"])
            e["last"] = max(e["last"], s["date"])
    for e in entries.values():
        e["tier"] = min(e["tiers"])
        e["tiers"] = {str(k): v for k, v in e["tiers"].items()}
    ordered = dict(sorted(entries.items(), key=lambda kv: (kv[1]["tier"], -kv[1]["count"], kv[0])))
    return {
        "updated": str(person["today"]),
        "total_words": total,
        "distinct": len(entries),
        "phrases": textkit.ngrams(phrases_in),
        "words": ordered,
    }


def render(person, lex):
    lines = [
        f"# Surface lexicon: {person['name']}",
        f"Updated {lex['updated']} · {lex['total_words']:,} words · {lex['distinct']:,} distinct · "
        + ", ".join(f"{s['title']} ({s['date']}, tier {s['tier']})" for s in person["sources"]),
        "",
        "Every word the person used, most used first. A word used once still counts.",
        "",
        "## Recurring phrases",
        ", ".join(f"\"{g}\" ×{c}" for g, c in lex["phrases"]) or "none yet",
    ]
    for tier, title in TIER_NAMES.items():
        ws = [(w, e["count"]) for w, e in lex["words"].items() if e["tier"] == tier]
        lines += ["", f"## {title}", ", ".join(f"{w} ×{c}" for w, c in ws) or "none yet"]
    return "\n".join(lines)


def run(person):
    lex = profile(person)
    textkit.write_memory(person, "lexicon.json", json.dumps(lex, indent=1))
    return textkit.write_memory(person, "lexicon.md", render(person, lex))


def coverage(text, lex):
    ws = textkit.words(text)
    tiers, outside = Counter(), Counter()
    for w in ws:
        e = lex["words"].get(w)
        if e:
            tiers[e["tier"]] += 1
        else:
            outside[w] += 1
    n = max(len(ws), 1)
    return {
        "words": len(ws),
        "by_tier": {t: round(c / n * 100, 1) for t, c in sorted(tiers.items())},
        "outside_pct": round(sum(outside.values()) / n * 100, 1),
        "outside": outside.most_common(),
    }


if __name__ == "__main__":
    print(run(textkit.load(textkit.character_arg())))
