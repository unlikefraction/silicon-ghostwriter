#!/usr/bin/env python3
"""Clean a voice note's transcript: the exact part in code, and the check on the rest.

usage:
    .venv/bin/python tools/clean.py code RAW OUT     strip what needs no judgment, write OUT
    .venv/bin/python tools/clean.py check RAW CLEAN  confirm CLEAN only removed words from RAW
    .venv/bin/python tools/clean.py plain CLEAN      print CLEAN without its timestamps

RAW is a transcript.md written by tools/transcribe.py. Cleaning only ever removes words, so
the check passes when every word left in CLEAN appears in RAW, in the same order.
The judgment calls (filler "like", false starts, self-corrections) are the runner's: see
prompts/cleaning.md.
"""

import re
import sys
from pathlib import Path

PARA = re.compile(r"^(\*\*\[\d{1,2}:\d{2}(?::\d{2})?\][^*]*\*\*)\s*(.*)$")
HESITATIONS = r"(?:u+m+|u+h+|a+h+|e+r+m*|h+m+|m{2,}|m+-?h+m+)"
WORDS = re.compile(r"[a-z0-9']+")


def transcript(md):
    """The transcript section of a transcript.md, or the whole file if it has none."""
    if "## Transcript" in md:
        md = md.split("## Transcript", 1)[1].split("\n## ", 1)[0]
    return md.strip()


def clean_body(t):
    t = re.sub(r"\s*\[[^\]]*\]", "", t)                                   # sound tags
    t = re.sub(rf"(?i)\b{HESITATIONS}\b[,.]?", "", t)                       # um, uh, ah
    t = re.sub(r"\S+--", "", t)                                            # cut-off words
    t = re.sub(r"(?i)\b(\w+)(?:,?\s+\1\b)+", r"\1", t)                     # stutters: or, or, or
    t = re.sub(r"(?i),?\s*\bright\?", ".", t)                              # closing "right?"
    t = re.sub(r"(^|[.?!]\s+)[Ss]o\b,?\s*", r"\1", t)                      # opening "So"
    # tidy what the removals left behind
    t = re.sub(r"(?i)\b(and|but|or),\s", r"\1 ", t)                        # "and, see" once "um" is gone
    t = re.sub(r"\s+([,.?!])", r"\1", t)
    t = re.sub(r"([,.?!])[,]+", r"\1", t)
    t = re.sub(r",([.?!])", r"\1", t)
    t = re.sub(r"(^|[.?!]\s+),\s*", r"\1", t)
    t = re.sub(r"\.{2,}", ".", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" ,")
    t = re.sub(r"(^|[.?!]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), t)
    return t


def code_pass(raw):
    out = []
    for para in transcript(raw).split("\n\n"):
        para = para.strip()
        if not para:
            continue
        m = PARA.match(para)
        stamp, body = (m.group(1), m.group(2)) if m else ("", para)
        body = clean_body(body)
        if body:
            out.append(f"{stamp} {body}".strip())
    return "\n\n".join(out) + "\n"


def plain(md):
    return "\n\n".join(PARA.sub(r"\2", p.strip()) for p in transcript(md).split("\n\n") if p.strip()) + "\n"


def words(md):
    text = re.sub(r"\*\*\[[^\]]*\][^*]*\*\*", " ", transcript(md))
    text = re.sub(r"\[[^\]]*\]", " ", text)
    return WORDS.findall(text.lower().replace("’", "'"))


def check(raw, clean):
    """None if clean only removed words from raw, else a message naming the first word that wasn't."""
    rw, cw = words(raw), words(clean)
    i = 0
    for n, w in enumerate(cw):
        while i < len(rw) and rw[i] != w:
            i += 1
        if i == len(rw):
            context = " ".join(cw[max(0, n - 6):n + 4])
            return f'"{w}" is not in the raw transcript at this point: …{context}…'
        i += 1
    return None


def main():
    args = sys.argv[1:]
    if len(args) == 3 and args[0] == "code":
        Path(args[2]).write_text(code_pass(Path(args[1]).read_text()))
        print(f"wrote {args[2]}")
    elif len(args) == 3 and args[0] == "check":
        problem = check(Path(args[1]).read_text(), Path(args[2]).read_text())
        if problem:
            sys.exit(f"not delete-only: {problem}")
        print(f"ok: only removes words ({len(words(Path(args[1]).read_text()))} in, "
              f"{len(words(Path(args[2]).read_text()))} out)")
    elif len(args) == 2 and args[0] == "plain":
        sys.stdout.write(plain(Path(args[1]).read_text()))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
