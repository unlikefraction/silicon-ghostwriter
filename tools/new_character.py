#!/usr/bin/env python3
"""Make a new character: a fresh copy of the starting files in memories/<character ID>/.

usage:
    .venv/bin/python tools/new_character.py <character ID> [--name "their name"] [--for "what it's for"]

A carbon's first character is their carbon ID (c:handle); any other adds a label
(c:handle.linkedin). The starting files always come from .starterbase/memories/default/,
so every character begins the same way. It never touches a character that already exists.
"""

import argparse
import filecmp
import re
import shutil
import sys

import textkit

BASE = textkit.HOME / ".starterbase" / "memories" / "default"
DEFAULT = textkit.MEMORIES / "default"
ID = re.compile(r"^c:[A-Za-z0-9][A-Za-z0-9_-]*(\.[A-Za-z0-9][A-Za-z0-9_-]*)?$")


def same_files(a, b):
    """True when folders a and b hold the same files with the same contents."""
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.funny_files:
        return False
    _, mismatch, errors = filecmp.cmpfiles(a, b, cmp.common_files, shallow=False)
    return not mismatch and not errors and all(same_files(a / d, b / d) for d in cmp.common_dirs)


def person_md(base_text, character, name, purpose):
    """The starting person.md's fields, filled in, under the character's own heading."""
    filled = {"Name": name, "Carbon ID": character.split(".")[0], "This character is for": purpose}
    lines = [f"# {name or character}", ""]
    for line in base_text.splitlines():
        m = re.match(r"- \*\*(.+?):\*\*\s*(.*)", line)
        if m:
            lines.append(f"- **{m[1]}:** {filled.get(m[1]) or m[2]}".rstrip())
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("character", help="c:handle for a carbon's first character, c:handle.label for any other")
    ap.add_argument("--name", default="", help="the carbon's name")
    ap.add_argument("--for", dest="purpose", default="", help="what this character is for")
    a = ap.parse_args()

    if not ID.match(a.character):
        sys.exit(f"not a character ID: {a.character}. Use their carbon ID (c:handle), or c:handle.<label> "
                 "for another character of the same carbon.")
    target = textkit.MEMORIES / a.character
    if target.exists():
        sys.exit(f"memories/{a.character}/ already exists. A character is never remade or overwritten.")
    if not (BASE / "person.md").is_file():
        sys.exit(f"the starting files are missing: {BASE}. Don't make the folder by hand; "
                 "tell the carbon the silicon needs fixing.")

    shutil.copytree(BASE, target)
    if not same_files(target, BASE):
        shutil.rmtree(target)
        sys.exit("the copy didn't match the starting files, so nothing was made. Try again.")
    (target / "person.md").write_text(person_md((BASE / "person.md").read_text(), a.character, a.name, a.purpose))

    print(f"made memories/{a.character}/:")
    for f in sorted(p.relative_to(target) for p in target.rglob("*") if p.is_file()):
        print(f"  {f}")
    missing = [label for label, value in (("their name", a.name), ("what it's for", a.purpose)) if not value]
    if missing:
        print(f"person.md still needs {' and '.join(missing)}: fill it in by hand.")

    # The folder the starter ships has done its job once a real character exists.
    if DEFAULT.is_dir():
        if same_files(DEFAULT, BASE):
            shutil.rmtree(DEFAULT)
            print("removed memories/default/: the unused starting folder, identical to .starterbase's.")
        else:
            print("memories/default/ has changed since the start, so it was left alone. Look at what was "
                  "saved in it and move it into the right character.")


if __name__ == "__main__":
    main()
