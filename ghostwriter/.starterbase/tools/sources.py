#!/usr/bin/env python3
"""A character's training data: list it, add to it, or print all of it with tiers for learning.

usage:
    .venv/bin/python tools/sources.py --character <id>          every source in use, tiered, with its text
    .venv/bin/python tools/sources.py list --character <id>     one line per source, including ones too old to use
    .venv/bin/python tools/sources.py add --character <id> --title T --kind written|voice|inspiration
                                          --date YYYY-MM-DD --path P [--url LINK] [--proud "why they're proud of it"]

P is relative to the character's folder (memories/<id>/): a markdown file for writing,
like training/2026-10-01-launch.md, or a folder made by tools/transcribe.py (with a
clean.md) for a voice note.

LINK is where the piece came from, if it came from a link: its canonical source. Adding a
path or a link that's already listed replaces that entry.
"""

import argparse
import json
import sys
from datetime import date

import textkit


def read(character):
    path = textkit.sources_path(character)
    return json.loads(path.read_text()) if path.exists() else {"sources": []}


def main():
    character = textkit.character_arg()
    if len(sys.argv) == 1:
        person = textkit.load(character)
        print(f"# Training data: {person['name']} ({character})\nToday: {person['today']}\n")
        print(textkit.sources_block(person) or "No training data yet.")
        return
    if sys.argv[1] == "list":
        today = date.today()
        for s in read(character)["sources"]:
            tier, bucket = textkit.tier_of(s, today)
            used = f"tier {tier}" + (f", {bucket}" if bucket else "") if tier else "not used: older than a year"
            print(f"- {s['date']} · {s['kind']} · {used} · {s['title']} · {s['path']}"
                  + (f" · {s['url']}" if s.get("url") else ""))
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["add"])
    ap.add_argument("--title", required=True)
    ap.add_argument("--kind", required=True, choices=["written", "voice", "inspiration"])
    ap.add_argument("--date", required=True, type=date.fromisoformat)
    ap.add_argument("--path", required=True)
    ap.add_argument("--url", help="the link it came from: its canonical source")
    ap.add_argument("--proud", help="why the person is proud of it")
    a = ap.parse_args()
    if not (textkit.character_dir(character) / a.path).exists():
        sys.exit(f"no such file or folder in {character}: {a.path}")
    spec = read(character)
    entry = {"title": a.title, "kind": a.kind, "date": str(a.date), "path": a.path}
    if a.url:
        entry["url"] = a.url
    if a.proud:
        entry["proud"] = a.proud
    same = [s for s in spec["sources"] if s["path"] == a.path or (a.url and s.get("url") == a.url)]
    spec["sources"] = [s for s in spec["sources"] if s not in same] + [entry]
    path = textkit.sources_path(character)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    tier, bucket = textkit.tier_of(entry, date.today())
    print(f"added to {character}: {a.title} · " + (f"tier {tier}" + (f", {bucket}" if bucket else "") if tier
                                               else "older than a year and not marked proud, so it won't be used"))
    for s in same:
        if s["path"] != a.path:
            print(f"replaced {s['path']}, which came from the same link; its file is still in the folder")


if __name__ == "__main__":
    main()
