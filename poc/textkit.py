"""Shared helpers for nodes: people, their sources, tiers, words, memory files."""

import importlib.util
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
NODES = HERE / "nodes"
PEOPLE = HERE / "people"

HESITATION = re.compile(r"(u+m+|u+h+|a+h+|e+r+m*|h+m+|m{2,}|m+-?h+m+)")
WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")


def words(text):
    """Lowercased words, minus hesitation sounds and cut-off fragments ("th-")."""
    out = []
    for raw in WORD.findall(text):
        if raw.endswith("-"):
            continue
        w = raw.lower().replace("’", "'").strip("'-")
        if w and not HESITATION.fullmatch(w):
            out.append(w)
    return out


def ngrams(ws, sizes=(3, 4, 5), min_count=2, limit=40):
    grams = Counter()
    for n in sizes:
        for i in range(len(ws) - n + 1):
            gram = ws[i:i + n]
            if len(set(gram)) > 1:
                grams[" ".join(gram)] += 1
    common = [(g, c) for g, c in grams.most_common(limit * 3) if c >= min_count]
    # drop a phrase when a longer one containing it repeats as often
    return [
        (g, c) for g, c in common
        if not any(g != h and g in h and d >= c for h, d in common)
    ][:limit]


def tier_of(kind, day, today, keep=False):
    """1: own, last 3 months · 2: inspiration · 3: own, 3 to 12 months · None: too old.

    keep: a source older than a year that the person asked to use anyway stays tier 3.
    """
    if kind == "inspiration":
        return 2, None
    age = (today - day).days
    if age > 365 and not keep:
        return None, None
    if age <= 91:
        return 1, None
    start = age // 91 * 3
    return 3, f"{start} to {start + 3} months ago"


def _transcript_section(md):
    body = md.split("## Transcript", 1)[-1]
    return body.split("\n## ", 1)[0].strip()


def _prose(md):
    """The person's own prose in a written source, for counting: no code, quotes or links."""
    md = re.sub(r"```.*?```", "", md, flags=re.S)  # code blocks
    md = re.sub(r"`[^`\n]*`", "", md)  # inline code
    md = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", md)  # links keep their text
    md = re.sub(r"https?://\S+", "", md)
    lines = []
    for line in md.splitlines():
        if line.lstrip().startswith(">"):  # quoting someone else
            continue
        if line.strip() in {"* * *", "---", "***"}:
            continue
        letters = sum(c.isalpha() for c in line)
        if line.strip() and letters < 0.6 * len(line.replace(" ", "")) \
                and not re.search(r"[A-Za-z]{4}", line):  # ascii diagrams
            continue
        line = re.sub(r"^\s*#+\s*", "", line)  # heading marks
        line = re.sub(r"(\*\*|__)(.+?)\1", r"\2", line)  # bold
        line = re.sub(r"(?<!\w)[*_](\S.*?\S|\S)[*_](?!\w)", r"\1", line)  # italic
        lines.append(line)
    return "\n".join(lines)


def load_person(slug, today=None):
    today = today or date.today()
    pdir = PEOPLE / slug
    spec = json.loads((pdir / "sources.json").read_text())
    sources = []
    for s in spec["sources"]:
        day = date.fromisoformat(s["date"])
        tier, bucket = tier_of(s["kind"], day, today, s.get("keep", False))
        if tier is None:
            continue
        path = HERE / s["path"]
        if path.is_dir():  # a transcribed voice note folder
            text = _transcript_section((path / "transcript.md").read_text())
            # audio events like [clears throat] are sounds, not words
            plain = re.sub(r"\s*\[[^\]]+\]", "", (path / "transcript.txt").read_text())
            analysis = json.loads((path / "analysis.json").read_text())
            spoken = True
        else:
            text = path.read_text()
            plain = _prose(text)
            analysis, spoken = None, False
        sources.append({
            **s, "day": day, "tier": tier, "bucket": bucket,
            "text": text, "plain": plain, "analysis": analysis, "spoken": spoken,
        })
    return {"slug": slug, "name": spec["name"], "dir": pdir, "sources": sources, "today": today}


def sources_block(person):
    parts = []
    for s in person["sources"]:
        tier = f"tier {s['tier']}" + (f", {s['bucket']}" if s["bucket"] else "")
        if s.get("keep") and (person["today"] - s["day"]).days > 365:
            tier += ", kept by request"
        kind = "spoken, transcribed" if s["spoken"] else s["kind"]
        parts.append(f"### {s['title']}\n{s['date']} · {kind} · {tier}\n\n{s['text']}")
    return "\n\n".join(parts)


def memory_path(person, name):
    return person["dir"] / "memory" / name


def read_memory(person, name):
    path = memory_path(person, name)
    return path.read_text() if path.exists() else ""


def write_memory(person, name, text):
    path = memory_path(person, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n")
    return path


def node_dir(node):
    return next(NODES.glob(f"*-{node}"))


def node_code(node, filename):
    path = node_dir(node) / filename
    spec = importlib.util.spec_from_file_location(f"{node}_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
