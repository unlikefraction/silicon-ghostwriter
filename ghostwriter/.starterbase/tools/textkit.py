"""Shared helpers for the tools: the silicon's home, characters, training data, tiers, words, memory.

Each character is one folder, memories/<character>/, and nothing is shared between characters: its
person.md, its training/ data, its learnings/ and every node's memory. Paths inside a
character's training/sources.json are relative to that folder.
"""

import json
import os
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def _home():
    """The silicon's home: SILICON_HOME, else the first folder up that holds memories/ and prompts/."""
    if os.environ.get("SILICON_HOME"):
        return Path(os.environ["SILICON_HOME"]).resolve()
    return next((d for d in TOOLS.parents if (d / "memories").is_dir() and (d / "prompts").is_dir()), TOOLS.parent)


HOME = _home()
MEMORIES = HOME / "memories"
# a node's own copy of the tools (anywhere but tools/) never writes into a character's folder:
# it writes beside itself, in out/<character>/
COPY = TOOLS != HOME / "tools"
OUT = TOOLS / "out"
CHARACTER_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:._-]*$")

HESITATION = re.compile(r"(u+m+|u+h+|a+h+|e+r+m*|h+m+|m{2,}|m+-?h+m+)")
WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
STAMP = re.compile(r"\*\*\[\d{1,2}:\d{2}(?::\d{2})?\][^*]*\*\*\s*")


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


def tier_of(source, today):
    """1: own, last 3 months · 2: inspiration · 3: proud of · 4: own, 3 to 12 months · None: too old."""
    if source.get("kind") == "inspiration":
        return 2, None
    age = (today - date.fromisoformat(source["date"])).days
    if age <= 91:
        return 1, None
    if source.get("proud"):
        return 3, "proud of it"
    if age > 365:
        return None, None
    start = age // 91 * 3
    return 4, f"{start} to {start + 3} months ago"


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


def character_dir(character):
    d = MEMORIES / character
    if not CHARACTER_ID.match(character) or not d.is_dir():
        sys.exit(f"no such character: {character} (every character is a folder in memories/)")
    return d


def character_arg(args=None):
    """Take --character <id> out of the command line; every tool that reads a character needs it."""
    args = sys.argv if args is None else args
    if "--character" not in args or args.index("--character") + 1 >= len(args):
        sys.exit("which character? add --character <id>, the character's folder name in memories/")
    i = args.index("--character")
    character = args[i + 1]
    del args[i:i + 2]
    return character


def sources_path(character):
    return character_dir(character) / "training" / "sources.json"


def person_name(character):
    """Their name from person.md's **Name:** line, else its heading, else the character ID."""
    path = character_dir(character) / "person.md"
    text = path.read_text() if path.exists() else ""
    m = re.search(r"^- \*\*Name:\*\*[ \t]*(\S.*)$", text, re.M)
    if m:
        return m.group(1).strip()
    heading = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), "")
    return heading if heading and heading != "Default character" else character


def load(character, today=None):
    """One character's person and every training source still in use, with its tier and text.

    A voice note is a folder made by tools/transcribe.py; its clean.md (cleaned by the
    runner, one timestamp per paragraph) is what memory learns from.
    """
    today = today or date.today()
    d = character_dir(character)
    spec_path = sources_path(character)
    spec = json.loads(spec_path.read_text()) if spec_path.exists() else {"sources": []}
    sources = []
    for s in spec["sources"]:
        tier, bucket = tier_of(s, today)
        if tier is None:
            continue
        path = d / s["path"]
        if path.is_dir():
            text = (path / "clean.md").read_text().strip()
            plain = STAMP.sub("", text)
            spoken = True
        else:
            text = path.read_text()
            plain = _prose(text)
            spoken = False
        # speech markers stay in the raw transcript's analysis.json; memory never learns them
        sources.append({**s, "day": date.fromisoformat(s["date"]), "tier": tier, "bucket": bucket,
                        "text": text, "plain": plain, "analysis": None, "spoken": spoken})
    return {"character": character, "dir": d, "name": person_name(character), "sources": sources, "today": today}


def sources_block(person):
    parts = []
    for s in person["sources"]:
        tier = f"tier {s['tier']}" + (f", {s['bucket']}" if s["bucket"] else "")
        kind = "spoken, transcribed and cleaned" if s["spoken"] else s.get("kind", "written")
        link = f"\nSource: {s['url']}" if s.get("url") else ""
        why = f"\nProud of it because: {s['proud']}" if s.get("proud") else ""
        parts.append(f"### {s['title']}\n{s['date']} · {kind} · {tier}{link}{why}\n\n{s['text']}")
    return "\n\n".join(parts)


def memory_path(person, name):
    """Where a tool writes: the character's folder, or for a copy of the tools, the copy's out/ folder."""
    return (OUT / person["character"] if COPY else person["dir"]) / name


def read_memory(person, name):
    """A copy reads what it wrote itself first, then the character's folder."""
    for path in (memory_path(person, name), person["dir"] / name):
        if path.exists():
            return path.read_text()
    return ""


def write_memory(person, name, text):
    path = memory_path(person, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n")
    return path
