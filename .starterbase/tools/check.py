#!/usr/bin/env python3
"""Check a piece against the hard rules.

usage:
    .venv/bin/python tools/check.py FILE [--plain-text]

Em dashes are never allowed. With --plain-text (LinkedIn, X, email, chat), markdown is not
allowed either: it shows up as literal symbols there. Prints each problem and exits 1 if
there are any.
"""

import re
import sys
from pathlib import Path


def problems(text, plain_text):
    found = []
    if n := text.count("—"):
        found.append(f"{n} em dash{'es' if n > 1 else ''}")
    if plain_text:
        checks = {
            "title or heading line": r"^#+\s",
            "bold or italic span": r"(\*\*|__)\S.*?\1|(?<![\w*])[*_]\S[^*_\n]*?[*_](?![\w*])",
            "markdown link": r"\[[^\]]+\]\([^)]+\)",
        }
        for name, pattern in checks.items():
            if n := len(re.findall(pattern, text, re.M)):
                found.append(f"{n} {name}{'s' if n > 1 else ''}")
    return found


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    found = problems(Path(args[0]).read_text(), "--plain-text" in sys.argv)
    for f in found:
        print(f"- {f}")
    if found:
        sys.exit(1)
    print("ok")


if __name__ == "__main__":
    main()
