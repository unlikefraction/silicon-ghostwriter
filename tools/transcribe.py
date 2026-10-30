#!/usr/bin/env python3
"""Transcribe a voice note with ElevenLabs Scribe v2 and pull out everything useful.

Keeps the speech verbatim (fillers, false starts, laughs) because how someone talks
is the raw material for writing like them.

usage:
    .venv/bin/python tools/transcribe.py path/to/note.m4a --out workspace/runs/<run>/note [--character <id>] [--no-keyterms]

writes into the --out folder:
    <audio>          the original recording
    scribe.json      raw Scribe response (word + character timings, logprobs, events)
    transcript.md    readable transcript plus delivery notes
    transcript.txt   plain verbatim text
    transcript.srt   subtitles, for scrubbing the audio against the text
    analysis.json    everything computed for transcript.md, for agents to read
"""

import argparse
import json
import math
import os
import re
import shutil
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import requests

HERE = Path(os.environ.get("SILICON_HOME") or Path(__file__).resolve().parent.parent)
API = "https://api.elevenlabs.io/v1/speech-to-text"

NOTABLE_PAUSE = 0.6  # seconds; a beat worth noting
PARAGRAPH_PAUSE = 1.2  # after a sentence end, starts a new paragraph
HARD_PAUSE = 2.5  # starts a new paragraph even mid-sentence
LOW_CONFIDENCE = 0.5  # word probability below this gets flagged for review

# Hesitation sounds, however long they were drawn out ("ummm" counts as um).
HESITATIONS = {
    "um": r"u+m+", "uh": r"u+h+", "ah": r"a+h+", "er": r"e+r+m*",
    "hmm": r"h+m+", "mm": r"m{2,}", "mhm": r"m+-?h+m+",
}
# Counts include non-filler uses of "like", "so", "right" etc. — read them as tendencies.
FILLERS = [
    "like", "you know", "i mean", "basically", "actually", "literally", "so", "right",
    "okay", "kind of", "sort of", "yeah", "just",
]
STOPWORDS = set("""
a an and are as at be but by for from has have he her his i if in into is it its
me my no not of on or our she so that the their them then there these they this to
was we were what when which who will with you your i'm it's that's don't can do
just like yeah um uh okay right gonna wanna kind sort also very really all about
would could should because how than too been being did does going thing things
""".split())


def load_key():
    key = os.environ.get("ELEVENLABS_API_KEY")
    env = HERE / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("ELEVENLABS_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("'\"")
    if not key:
        sys.exit("ELEVENLABS_API_KEY missing: add it to .env in the silicon's home")
    return key


def load_keyterms(character):
    """Names and terms this character uses, one per line, so Scribe spells them right."""
    path = HERE / "memories" / character / "keyterms.txt" if character else None
    if not path or not path.exists():
        return []
    terms = [t.strip() for t in path.read_text().splitlines()]
    return [t for t in terms if t and not t.startswith("#")]


def scribe(audio, key, keyterms):
    data = [
        ("model_id", "scribe_v2"),
        ("diarize", "true"),
        ("tag_audio_events", "true"),
        ("timestamps_granularity", "character"),
        ("no_verbatim", "false"),
        ("entity_detection", "all"),
    ]
    data += [("keyterms", t) for t in keyterms]
    with open(audio, "rb") as f:
        r = requests.post(
            API,
            headers={"xi-api-key": key},
            data=data,
            files={"file": (audio.name, f)},
            timeout=1800,
        )
    if r.status_code != 200:
        sys.exit(f"Scribe failed ({r.status_code}): {r.text}")
    return r.json()


def clock(secs, millis=False):
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    if millis:
        return f"{int(h):02}:{int(m):02}:{int(s):02},{int(round((s % 1) * 1000)) % 1000:03}"
    return f"{int(h)}:{int(m):02}:{int(s):02}" if h else f"{int(m):02}:{int(s):02}"


def norm(word):
    return re.sub(r"[^\w'-]", "", word.lower())


def paragraphs(tokens):
    paras, cur, last, last_word = [], [], None, None
    for t in tokens:
        if t["type"] == "spacing":
            if cur:
                cur.append(t)
            continue
        if cur and last is not None:
            gap = t["start"] - last["end"]
            sentence_end = last_word is not None and last_word["text"].rstrip().endswith((".", "?", "!"))
            new_speaker = t.get("speaker_id") != last.get("speaker_id")
            if new_speaker or gap >= HARD_PAUSE or (gap >= PARAGRAPH_PAUSE and sentence_end):
                paras.append(cur)
                cur = []
        cur.append(t)
        last = t
        if t["type"] == "word":
            last_word = t
    if cur:
        paras.append(cur)
    return paras


def srt(content):
    cues, cur = [], []
    for t in content:
        if cur and (
            t["start"] - cur[-1]["end"] >= NOTABLE_PAUSE
            or t["end"] - cur[0]["start"] > 6
            or len(cur) >= 14
            or cur[-1]["text"].rstrip().endswith((".", "?", "!"))
        ):
            cues.append(cur)
            cur = []
        cur.append(t)
    if cur:
        cues.append(cur)
    return "\n".join(
        f"{i}\n{clock(c[0]['start'], True)} --> {clock(c[-1]['end'], True)}\n"
        + " ".join(t["text"] for t in c) + "\n"
        for i, c in enumerate(cues, 1)
    )


def analyse(resp):
    tokens = [t for t in resp.get("words", []) if t.get("start") is not None]
    content = [t for t in tokens if t["type"] != "spacing"]
    words = [t for t in content if t["type"] == "word"]
    duration = resp.get("audio_duration_secs") or (tokens[-1]["end"] if tokens else 0)

    pauses = []
    for i in range(1, len(content)):
        gap = content[i]["start"] - content[i - 1]["end"]
        if gap >= NOTABLE_PAUSE:
            pauses.append({
                "at": round(content[i - 1]["end"], 2),
                "secs": round(gap, 2),
                "before": " ".join(t["text"] for t in content[max(0, i - 6):i]),
                "after": " ".join(t["text"] for t in content[i:i + 6]),
            })
    lead = content[0]["start"] if content else 0
    tail = duration - content[-1]["end"] if content else 0
    speaking = max(duration - lead - tail - sum(p["secs"] for p in pauses), 1e-6)

    normed = [norm(t["text"]) for t in words]
    joined = " " + " ".join(normed) + " "

    held = {}
    for t, w in zip(words, normed):
        sound = next((k for k, p in HESITATIONS.items() if re.fullmatch(p, w)), None)
        if sound:
            held.setdefault(sound, []).append(t["end"] - t["start"])
    hesitations = {
        k: {"count": len(v), "avg_secs": round(sum(v) / len(v), 2), "longest_secs": round(max(v), 2)}
        for k, v in sorted(held.items(), key=lambda x: -len(x[1]))
    }
    fillers = {f: joined.count(f" {f} ") for f in FILLERS}
    fillers = {f: n for f, n in sorted(fillers.items(), key=lambda x: -x[1]) if n}

    repeats = Counter(
        normed[i] for i in range(1, len(normed)) if normed[i] and normed[i] == normed[i - 1]
    )
    cutoffs = [t["text"] for t in words if t["text"].rstrip(",.").endswith("-")]

    ngrams = Counter()
    for n in (3, 4, 5):
        for i in range(len(normed) - n + 1):
            gram = normed[i:i + n]
            if all(gram) and len(set(gram)) > 1:
                ngrams[" ".join(gram)] += 1
    phrases = [{"phrase": p, "count": c} for p, c in ngrams.most_common(60) if c >= 2]
    # drop phrases fully contained in a longer one that repeats as often
    phrases = [
        p for p in phrases
        if not any(p is not q and p["phrase"] in q["phrase"] and q["count"] >= p["count"] for q in phrases)
    ][:25]

    vocab = Counter(
        w for w in normed
        if len(w) > 2 and w not in STOPWORDS and not any(re.fullmatch(p, w) for p in HESITATIONS.values())
    )

    low = sorted(
        (
            {"word": t["text"], "at": round(t["start"], 2), "p": round(math.exp(t["logprob"]), 2)}
            for t in words
            if t.get("logprob") is not None and math.exp(t["logprob"]) < LOW_CONFIDENCE
        ),
        key=lambda x: x["p"],
    )

    speakers = Counter()
    for t in words:
        speakers[t.get("speaker_id") or "speaker_0"] += t["end"] - t["start"]

    text = resp.get("text", "")
    # Scribe tags one mention several ways (Claude → name, name_given, product); fold them.
    by_text = {}
    for e in resp.get("entities") or []:
        if e["entity_type"] in ("cardinal", "ordinal"):
            continue
        kinds = by_text.setdefault(e["text"], Counter())
        kinds[e["entity_type"]] += 1
    entities = sorted(
        ({"text": t, "types": sorted(k), "count": max(k.values())} for t, k in by_text.items()),
        key=lambda e: -e["count"],
    )

    return {
        "language": resp.get("language_code"),
        "language_probability": round(resp.get("language_probability") or 0, 3),
        "duration_secs": round(duration, 1),
        "speaking_secs": round(speaking, 1),
        "word_count": len(words),
        "wpm_overall": round(len(words) / (duration / 60), 1) if duration else 0,
        "wpm_speaking": round(len(words) / (speaking / 60), 1),
        "sentences": len(re.findall(r"[.?!]+", text)),
        "pauses": {
            "count": len(pauses),
            "total_secs": round(sum(p["secs"] for p in pauses), 1),
            "longest": sorted(pauses, key=lambda p: -p["secs"])[:12],
        },
        "hesitations": hesitations,
        "fillers": fillers,
        "repeats": dict(repeats.most_common()),
        "cutoffs": cutoffs,
        "audio_events": [
            {"event": t["text"], "at": round(t["start"], 2)} for t in content if t["type"] == "audio_event"
        ],
        "signature_phrases": phrases,
        "top_words": [{"word": w, "count": c} for w, c in vocab.most_common(40)],
        "low_confidence": low[:30],
        "speakers": {s: round(secs, 1) for s, secs in speakers.most_common()},
        "entities": entities,
    }


def render_md(slug, audio_name, resp, a):
    tokens = [t for t in resp.get("words", []) if t.get("start") is not None]
    multi = len(a["speakers"]) > 1
    lines = [
        f"# Voice note: {slug}",
        "",
        f"- **File:** `{audio_name}` · {clock(a['duration_secs'])} · "
        f"language `{a['language']}` ({a['language_probability']:.0%})",
        f"- **Pace:** {a['word_count']} words · {a['wpm_overall']} wpm overall · "
        f"{a['wpm_speaking']} wpm while talking",
        f"- **Pauses:** {a['pauses']['count']} of {NOTABLE_PAUSE}s+ "
        f"({a['pauses']['total_secs']}s total)",
    ]
    if a["hesitations"]:
        lines.append("- **Hesitations:** " + ", ".join(
            f"{k} ×{v['count']} (avg {v['avg_secs']}s, longest {v['longest_secs']}s)"
            for k, v in a["hesitations"].items()
        ))
    if a["fillers"]:
        lines.append("- **Fillers:** " + ", ".join(f"{f} ×{n}" for f, n in a["fillers"].items()))
    if a["audio_events"]:
        events = Counter(e["event"] for e in a["audio_events"])
        lines.append("- **Audio events:** " + ", ".join(f"{e} ×{n}" for e, n in events.items()))
    if multi:
        lines.append("- **Speakers:** " + ", ".join(f"{s} {clock(v)}" for s, v in a["speakers"].items()))

    lines += ["", "## Transcript", ""]
    for para in paragraphs(tokens):
        body = "".join(t["text"] for t in para).strip()
        who = f" {para[0].get('speaker_id')}" if multi else ""
        lines += [f"**[{clock(para[0]['start'])}]{who}** {body}", ""]

    if a["signature_phrases"]:
        lines += ["## Recurring phrases", ""]
        lines += [f"- “{p['phrase']}” ×{p['count']}" for p in a["signature_phrases"]]
        lines.append("")
    if a["pauses"]["longest"]:
        lines += ["## Longest pauses", ""]
        lines += [
            f"- **{p['secs']}s** at {clock(p['at'])}: …{p['before']} ⏸ {p['after']}…"
            for p in a["pauses"]["longest"]
        ]
        lines.append("")
    if a["repeats"] or a["cutoffs"]:
        lines += ["## Restarts", ""]
        if a["repeats"]:
            lines.append("- Doubled words: " + ", ".join(f"“{w} {w}” ×{n}" for w, n in a["repeats"].items()))
        if a["cutoffs"]:
            lines.append("- Cut-off words: " + ", ".join(f"“{c}”" for c in a["cutoffs"]))
        lines.append("")
    if a["low_confidence"]:
        lines += ["## Check these (low confidence)", ""]
        lines += [f"- “{w['word']}” at {clock(w['at'])} (p={w['p']})" for w in a["low_confidence"]]
        lines.append("")
    if a["entities"]:
        lines += ["## Entities", ""]
        lines += [f"- {e['text']} ×{e['count']} ({', '.join(e['types'])})" for e in a["entities"]]
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio", type=Path)
    ap.add_argument("--out", type=Path, required=True, help="folder to write into (created if missing)")
    ap.add_argument("--character", help="use memories/<character>/keyterms.txt, if it exists")
    ap.add_argument("--no-keyterms", action="store_true", help="skip the character's keyterms.txt (saves the 20%% surcharge)")
    ap.add_argument("--reuse", action="store_true", help="re-render from an existing scribe.json, no API call")
    args = ap.parse_args()

    audio = args.audio.expanduser().resolve()
    if not audio.exists():
        sys.exit(f"no such file: {audio}")
    out = args.out.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    slug = out.name

    stored = out / audio.name
    if stored != audio:
        shutil.copy2(audio, stored)
    print(f"stored {stored}")

    raw = out / "scribe.json"
    if args.reuse and raw.exists():
        resp = json.loads(raw.read_text())
    else:
        keyterms = [] if args.no_keyterms else load_keyterms(args.character)
        print(f"transcribing with scribe_v2 ({len(keyterms)} keyterms)…")
        resp = scribe(stored, load_key(), keyterms)
        raw.write_text(json.dumps(resp, indent=2, ensure_ascii=False))

    a = analyse(resp)
    tokens = [t for t in resp.get("words", []) if t.get("start") is not None]
    (out / "analysis.json").write_text(json.dumps(a, indent=2, ensure_ascii=False))
    (out / "transcript.txt").write_text(resp.get("text", "").strip() + "\n")
    (out / "transcript.srt").write_text(srt([t for t in tokens if t["type"] != "spacing"]))
    (out / "transcript.md").write_text(render_md(slug, audio.name, resp, a))

    print(f"done: {out}/ · {clock(a['duration_secs'])} · {a['word_count']} words")


if __name__ == "__main__":
    main()
