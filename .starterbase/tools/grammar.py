"""Grammatical artifacts: function words, verb forms, clauses, sentences and marks, per 1,000 words.

usage:
    .venv/bin/python tools/grammar.py --character <id>              learn: writes grammar.json and grammar.md in that character's folder
                                                                     (a copy of the tools writes them in its own out/ instead)
    .venv/bin/python tools/grammar.py compare F --character <id>    file F against the character's own writing at F's length

Two kinds of count, and no NLP model of our own:
- exact: punctuation, contractions, pronouns and the other word lists, counted by rule
- labelled: Sonnet 5.5 labels every sentence (tense, voice, clauses, what "so" or "while"
  means, fragment or list item...), and code counts the labels. The instructions it gets
  are in tools/grammar-labels.md. Labels are cached in the character's folder, so a sentence is
  labelled once for each version of those instructions. A copy of the tools keeps its own cache.

The comparison is calibrated: a feature is flagged only when the draft falls outside what
the character's own writing does in stretches of the same length.
"""

import hashlib
import json
import random
import re
import statistics
import subprocess
import sys
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import textkit

MODEL, PROVIDER, EFFORT = "claude-sonnet-5-5", "claude-code-cli", "medium"
BATCH = 50  # units per Sonnet call: each call carries a fixed overhead, so batch generously
LABELS_PROMPT = Path(__file__).with_name("grammar-labels.md")
# part of every cached label's key, so changed labelling instructions mean fresh labels
LABELS_ID = hashlib.sha1(LABELS_PROMPT.read_bytes()).hexdigest()[:8]

SUBORDINATOR_PHRASES = ["even though", "as long as", "as soon as", "in case", "so that", "in order to"]
CONNECTIVES = [
    "however", "therefore", "thus", "hence", "anyway", "anyways", "also", "plus", "besides",
    "moreover", "furthermore", "additionally", "meanwhile", "otherwise", "instead", "still",
    "nevertheless", "nonetheless", "similarly", "likewise", "that said", "after all",
    "in fact", "on the other hand", "for example", "for instance", "in other words",
    "as a result", "in addition", "by contrast",
]
PRONOUNS = {
    "first_singular": {"i", "me", "my", "mine", "myself"},
    "first_plural": {"we", "us", "our", "ours", "ourselves"},
    "second": {"you", "your", "yours", "yourself", "yourselves"},
    "third_person": {"he", "him", "his", "himself", "she", "her", "hers", "herself",
                     "they", "them", "their", "theirs", "themselves"},
    "it": {"it", "its", "itself"},
}
INDEFINITES = {"someone", "somebody", "something", "anyone", "anybody", "anything", "everyone",
               "everybody", "everything", "nobody", "nothing", "none"}
FUNCTION_WORDS = set("""
a about above after again against all am an and any are as at be because been before being below between
both but by can could did do does doing down during each few for from further had has have having he her
here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not
now of off on once only or other our ours ourselves out over own same she should so some such than that
the their theirs them themselves then there these they this those through to too under until up very was
we were what when where which while who whom why will with would you your yours yourself yourselves also
though although since unless whether yet however therefore thus hence still even ever every many much
""".split())
MODALS = {
    "possibility": {"can", "could", "may", "might"},
    "necessity": {"must", "should", "ought", "need"},
    "prediction": {"will", "'ll", "would", "'d", "shall"},
}
SEMI_MODALS = ["have to", "has to", "had to", "need to", "needs to", "got to", "gotta", "going to", "gonna"]
VERB_CLASSES = {
    "private": "think thought feel felt know knew known believe guess suppose understand understood realize realise "
               "mean meant find found imagine assume doubt wonder remember forget forgot forgotten hope notice "
               "consider expect figure learn learnt decide recognize recognise conclude discover fear pretend",
    "public": "say said tell told explain mention argue claim ask describe write wrote written state admit complain "
              "agree announce declare report reply",
    "suasive": "suggest insist recommend propose demand request urge require command instruct",
    "seem_appear": "seem appear",
}
AMPLIFIERS = ["very", "really", "absolutely", "extremely", "totally", "completely", "damn", "super",
              "incredibly", "highly", "deeply", "fully", "entirely", "utterly", "truly", "insanely"]
DOWNTONERS = ["a bit", "a little", "kind of", "sort of", "slightly", "somewhat", "almost", "barely",
              "hardly", "fairly", "quite", "rather", "partly", "mostly"]
HEDGES = ["probably", "maybe", "perhaps", "possibly", "likely", "i think", "i guess", "i feel",
          "i suppose", "i believe", "it seems", "apparently", "presumably", "more or less", "in a way"]
EMPHATICS = ["actually", "just", "of course", "definitely", "literally", "certainly", "clearly",
             "obviously", "indeed", "for sure", "surely"]
QUANTIFIERS = ["a lot", "lots", "many", "most", "all", "every", "each", "few", "several", "plenty",
               "tons", "much", "both", "enough"]
TAGS = ["right", "you know", "okay", "yeah", "isn't it", "no", "huh"]
OPEN_FORMS = ["do not", "does not", "did not", "is not", "are not", "was not", "were not", "cannot",
              "can not", "will not", "would not", "should not", "could not", "have not", "has not",
              "i am", "it is", "that is", "there is", "we are", "they are", "you are", "i will",
              "we will", "i have", "we have", "let us"]
# "'s" only counts as a contraction after words where it can't be a possessive
CONTRACTION = re.compile(r"\b(?:\w+n't|\w+'(?:re|ll|ve|d|m)|(?:it|that|there|here|what|who|where|how|he|she|let)'s)\b")
NUMBER_WORDS = set("one two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty "
                   "hundred thousand million billion first second third half dozen".split())
PROFANITY = ("fuck", "shit", "damn", "crap", "bitch", "bastard", "bloody")
PUNCTUATION = {  # name: (shown as, pattern)
    "comma": (",", ","), "semicolon": (";", ";"), "colon": (":", ":"), "parenthesis": ("(", r"\("),
    "em_dash": ("—", "—"), "en_dash": ("–", "–"), "spaced_hyphen": (" - ", " - "),
    "ellipsis": ("…", r"…|\.\.\."), "exclamation": ("!", "!"), "question_mark": ("?", r"\?"),
    "straight_quote": ('"', '"'), "curly_quote": ("“”", "[“”]"), "slash": ("/", "/"),
}
UNRELIABLE_IN_SPEECH = {"sentences_.length", "sentences_.fragments", "sentences_.types", "punctuation"}
PROSE = {"s", "frag"}


def forms(words):
    """A verb list's spellings: base, -s, -ed, -ing, plus any irregular forms already listed."""
    out = set()
    for w in words.split():
        stem = w[:-1] if w.endswith("e") else w
        out |= {w, w + "s", w + "es", w + "d", w + "ed", stem + "ing", w + "ing"}
    return out


VERB_FORMS = {k: forms(v) for k, v in VERB_CLASSES.items()}


def phrase_counts(text, phrases):
    low = text.lower().replace("’", "'")
    out = Counter()
    for p in phrases:
        n = len(re.findall(rf"(?<![\w']){re.escape(p)}(?![\w'])", low))
        if n:
            out[p] = n
    return out


# ---------- units and labels ----------

def split_units(text):
    """Lines, then sentences within a line. Sonnet says which are sentences and which aren't."""
    units = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        for part in re.split(r"(?<=[.!?…])\s+(?=[\"“(\[]?[A-Za-z0-9])", line):
            if textkit.words(part):
                units.append(part.strip())
    return units


def key(unit):
    return hashlib.sha1((LABELS_ID + unit).encode()).hexdigest()[:16]


def ask_sonnet(message):
    session = f"gw-grammar-{uuid.uuid4().hex[:10]}"
    try:
        out = subprocess.run(["omni", "send", "--model", MODEL, "--provider", PROVIDER, "--effort", EFFORT,
                              "--json", session, message], capture_output=True, text=True, timeout=900)
    finally:
        subprocess.run(["omni", "stop", session], capture_output=True, text=True)
    events = [json.loads(l) for l in out.stdout.splitlines() if l.startswith("{")]
    errors = [e.get("text") for e in events if e.get("type") == "error"]
    if errors or out.returncode:
        raise RuntimeError(f"omni: {errors or out.stderr.strip()[:300]}")
    return "".join(e.get("text", "") for e in events if e.get("type") == "text")


def label_batch(batch):
    """[(i, text)] -> {i: label}. One retry for anything missing or malformed."""
    wanted, got = dict(batch), {}
    for _ in range(2):
        todo = [{"i": i, "t": t} for i, t in wanted.items() if i not in got]
        if not todo:
            break
        reply = ask_sonnet(LABELS_PROMPT.read_text() + "\n\nUnits:\n" + json.dumps(todo, ensure_ascii=False))
        try:
            parsed = json.loads(reply[reply.index("["):reply.rindex("]") + 1])
        except ValueError:
            continue
        for lab in parsed:
            if isinstance(lab, dict) and lab.get("i") in wanted:
                got[lab["i"]] = lab
    return got


def label_units(units, cache=None):
    """Label every unit, using and filling the cache ({key: label})."""
    cache = {} if cache is None else cache
    todo = [(i, u) for i, u in enumerate(units) if key(u) not in cache]
    batches = [todo[n:n + BATCH] for n in range(0, len(todo), BATCH)]
    with ThreadPoolExecutor(4) as pool:
        for batch, got in zip(batches, pool.map(label_batch, batches)):
            for i, u in batch:
                if i in got:
                    cache[key(u)] = {k: v for k, v in got[i].items() if k != "i"}
    missing = sum(1 for u in units if key(u) not in cache)
    if missing:
        print(f"warning: {missing} of {len(units)} units came back unlabelled; they count as plain sentences",
              file=sys.stderr)
    return [cache.get(key(u), {"kind": "s"}) for u in units]


# ---------- per-unit features ----------

def unit_features(text, lab):
    """{feature: Counter(items)} for one unit."""
    low = text.lower().replace("’", "'")
    ws = textkit.words(text)
    kind = lab.get("kind", "s")
    prose = kind in PROSE
    F = {}

    def put(name, items):
        F[name] = Counter(items)

    def plain(xs):  # a list of labels as plain words; ["pick", "up"] becomes "pick up"
        out = []
        for x in xs or []:
            if isinstance(x, list):
                x = " ".join(str(y) for y in x if isinstance(y, (str, int)))
            if isinstance(x, (str, int)) and str(x).strip():
                out.append(str(x).strip().lower())
        return out

    def L(k):
        return plain(lab.get(k))

    def pairs(k, size=2):  # a label's [word, kind, ...] entries, lowercased
        return [[str(y).lower() if y is not None else "" for y in x]
                for x in lab.get(k) or [] if isinstance(x, list) and len(x) >= size]

    # glue
    put("glue.coordinators", [c[0] for c in pairs("conj")])
    for job in ("cause", "concession", "condition", "time", "purpose", "comparison", "other"):
        put(f"glue.subordinators_{job}", [s[0] for s in pairs("sub") if s[1] == job])
    put("glue.subordinators_multiword", phrase_counts(text, SUBORDINATOR_PHRASES))
    put("glue.connectives", phrase_counts(text, CONNECTIVES))
    for person, words in PRONOUNS.items():
        put(f"glue.pronouns_{person}", [w for w in ws if w in words])
    put("glue.indefinite_pronouns", [w for w in ws if w in INDEFINITES])
    put("glue.function_words", [w for w in ws if w in FUNCTION_WORDS])

    # verbs
    verbs = pairs("verbs", 4)
    put("verbs.past_tense", [v[0] for v in verbs if v[1] == "past"])
    put("verbs.present_tense", [v[0] for v in verbs if v[1] == "pres"])
    put("verbs.future", [v[0] for v in verbs if v[1] == "fut"])
    put("verbs.perfect_aspect", [v[0] for v in verbs if v[2] in ("perf", "perfprog")])
    put("verbs.progressive_aspect", [v[0] for v in verbs if v[2] in ("prog", "perfprog")])
    put("verbs.passive", [v[0] for v in verbs if v[3] == "pass"])
    put("verbs.finite", [v[0] for v in verbs])
    modals = [m.lower() for m in L("modals")]
    for job, words in MODALS.items():
        put(f"verbs.modals_{job}", [m for m in modals if m in words])
    put("verbs.semi_modals", phrase_counts(text, SEMI_MODALS))
    for cls, words in VERB_FORMS.items():
        put(f"verbs.verbs_{cls}", [w for w in ws if w in words])
    put("verbs.existential_there", re.findall(r"\bthere(?:'s| is| are| was| were| will be)\b", low))
    put("verbs.phrasal_verbs", L("pv"))
    put("verbs.imperatives", [ws[0]] if prose and lab.get("type") == "cmd" and ws else [])
    put("verbs.questions", ["?"] if prose and lab.get("type") == "q" else [])
    tail = " ".join(ws[-2:])
    put("verbs.tag_questions", [t for t in TAGS if text.rstrip().endswith("?") and (tail == t or tail.endswith(" " + t))][:1])

    # nouns, adjectives, adverbs
    adj = lab.get("adj") if isinstance(lab.get("adj"), list) and len(lab.get("adj")) == 2 else [[], []]
    adj = [a if isinstance(a, list) else ["(adjective)"] * int(a or 0) for a in adj]
    put("modifiers.nominalisations", L("nom"))
    put("modifiers.gerunds", L("ger"))
    put("modifiers.adjectives_attributive", plain(adj[0]))
    put("modifiers.adjectives_predicative", plain(adj[1]))
    put("modifiers.comparatives", L("cmp"))
    put("modifiers.superlatives", L("sup"))
    put("modifiers.amplifiers", phrase_counts(text, AMPLIFIERS))
    put("modifiers.downtoners", phrase_counts(text, DOWNTONERS))
    put("modifiers.hedges", phrase_counts(text, HEDGES))
    put("modifiers.emphatics", phrase_counts(text, EMPHATICS))
    put("modifiers.quantifiers", phrase_counts(text, QUANTIFIERS))

    # clauses and sentences
    put("sentences_.prose_units", ["sentence"] if prose else [])
    put("sentences_.types", [{"stmt": "statement", "q": "question", "cmd": "command", "excl": "exclamation"}
                             .get(lab.get("type"), "statement")] if prose else [])
    tokens = [t.lower().replace("’", "'") for t in re.findall(r"[\w'’-]+", text)]  # keeps "3m", unlike words()
    put("sentences_.openers", tokens[:1] if prose else [])
    put("sentences_.openers_two_words", [" ".join(tokens[:2])] if prose and len(tokens) > 1 else [])
    put("sentences_.discourse_particles", [d.lower() for d in L("disc")])
    put("sentences_.relative_clauses", L("rel"))
    put("sentences_.that_kept", [c[0] for c in pairs("comp") if c[1] == "that"])
    put("sentences_.that_dropped", [c[0] for c in pairs("comp") if c[1] != "that"])
    put("sentences_.infinitives", L("inf"))
    put("sentences_.fragments", [" ".join(ws[:6])] if kind == "frag" else [])
    put("sentences_.negation_analytic", re.findall(r"\bnot\b|n't\b", low))
    put("sentences_.negation_synthetic", [w for w in ws if w in {"no", "nothing", "none", "nobody", "nowhere", "neither", "nor", "never"}])
    put("sentences_.contractions", CONTRACTION.findall(low))
    put("sentences_.open_forms", phrase_counts(text, OPEN_FORMS))
    put("sentences_.phrasal_coordination", [c[0] for c in pairs("conj") if c[1] == "phrase"])
    put("sentences_.clausal_coordination", [c[0] for c in pairs("conj") if c[1] == "clause"])

    # punctuation and marks
    for name, (shown, pattern) in PUNCTUATION.items():
        n = len(re.findall(pattern, text))
        put(f"punctuation.{name}", {shown: n} if n else {})
    put("punctuation.lowercase_sentence_starts", ["lowercase"] if prose and text.lstrip()[:1].islower() else [])
    put("punctuation.all_caps_words", [w for w in re.findall(r"\b[A-Z]{3,}\b", text)])
    put("punctuation.numerals", re.findall(r"\b\d[\d,.:]*\b", text))
    put("punctuation.number_words", [w for w in ws if w in NUMBER_WORDS])

    # texture
    put("texture.profanity", [w for w in ws if any(p in w for p in PROFANITY)])
    F["_words"] = len(ws)
    F["_prose_words"] = len(ws) if prose else 0
    F["_chars"] = sum(len(w) for w in ws)
    return F


def merge(feature_list):
    total = {}
    for F in feature_list:
        for k, v in F.items():
            if k.startswith("_"):
                total[k] = total.get(k, 0) + v
            else:
                total.setdefault(k, Counter()).update(v)
    return total


def values(T):
    """Every comparable number for a merged set of units: rates per 1,000 words, shares, averages."""
    n = max(T.get("_words", 0), 1)
    out = {k: sum(c.values()) / n * 1000 for k, c in T.items() if not k.startswith("_")}
    finite = sum(T.get("verbs.finite", Counter()).values())
    out["verbs.passive_share_pct"] = sum(T.get("verbs.passive", Counter()).values()) / max(finite, 1) * 100
    contracted = sum(T.get("sentences_.contractions", Counter()).values())
    opened = sum(T.get("sentences_.open_forms", Counter()).values())
    out["sentences_.contraction_share_pct"] = contracted / max(contracted + opened, 1) * 100
    prose = sum(T.get("sentences_.prose_units", Counter()).values())
    out["sentences_.length"] = T.get("_prose_words", 0) / max(prose, 1)
    out["texture.mean_word_length"] = T.get("_chars", 0) / n
    return out


# ---------- learning ----------

GROUP_TITLES = {
    "glue": "Glue words", "verbs": "Verbs", "modifiers": "Nouns, adjectives, adverbs",
    "sentences_": "Clauses and sentences", "punctuation": "Punctuation and marks", "texture": "Lexical texture",
}
HIDDEN = {"verbs.finite", "sentences_.prose_units"}
NOT_COMPARED = {"glue.function_words", "texture.profanity", "sentences_.openers", "sentences_.openers_two_words"}
SHORT_LISTS = {"glue.function_words": 80}
SPECIAL_UNITS = {"verbs.passive_share_pct": "%", "sentences_.contraction_share_pct": "%",
                 "sentences_.length": " words", "texture.mean_word_length": " letters"}


def unreliable(name, spoken):
    g, _, f = name.partition(".")
    return spoken and (name in UNRELIABLE_IN_SPEECH or g in UNRELIABLE_IN_SPEECH)


def profile(person):
    """Label every training sentence (cached), then count. Returns the memory and per-unit data for calibration."""
    cache = json.loads(textkit.read_memory(person, "grammar-labels.json") or "{}")
    per_source = []
    for si, s in enumerate(person["sources"]):
        units = split_units(s["plain"])
        per_source.append((si, s, units))
    every = [u for _, _, units in per_source for u in units]
    labels = dict(zip(map(key, every), label_units(every, cache)))
    textkit.write_memory(person, "grammar-labels.json", json.dumps(cache, ensure_ascii=False))

    calibration, feats_all = [], []
    for si, s, units in per_source:
        for u in units:
            F = unit_features(u, labels[key(u)])
            feats_all.append(F)
            calibration.append({"source": si, "spoken": s["spoken"], "words": F["_words"],
                                "counts": {k: (sum(v.values()) if not k.startswith("_") else v) for k, v in F.items()}})
    T = merge(feats_all)
    vals = values(T)
    ws = [w for s in person["sources"] for w in textkit.words(s["plain"])]
    window = min(500, len(ws))
    mattr = (statistics.mean(len(set(ws[i:i + window])) / window for i in range(0, max(len(ws) - window, 0) + 1, 50))
             if window else 0)
    features = {}
    for k in sorted(set(vals) | set(T)):
        if k.startswith("_") or k in HIDDEN:
            continue
        items = dict(T[k].most_common()) if k in T else {}
        features[k] = {"count": sum(T[k].values()) if k in T else 0, "value": round(vals.get(k, 0), 2), "items": items}
    features["texture.vocabulary_richness_mattr"] = {"count": len(set(ws)), "value": round(mattr, 3), "items": {}}
    features["texture.recurring_phrases"] = {"count": 0, "value": 0, "items": dict(textkit.ngrams(ws, limit=30))}
    gram = {"updated": str(person["today"]), "words": T.get("_words", 0),
            "sentences": sum(T.get("sentences_.prose_units", Counter()).values()),
            "spoken": any(s["spoken"] for s in person["sources"]),
            "labelled_by": f"{MODEL} ({EFFORT})", "features": features}
    return gram, calibration


def render(person, gram):
    lines = [
        f"# Grammatical artifacts: {person['name']}",
        f"Updated {gram['updated']} · {gram['words']:,} words · {gram['sentences']:,} sentences · "
        + ", ".join(f"{s['title']} ({s['date']}, tier {s['tier']})" for s in person["sources"]),
        "",
        "Rates are per 1,000 words unless marked. Counts are exact, or from labels "
        f"{gram['labelled_by']} put on every sentence. Lists are complete unless noted (full lists in grammar.json).",
    ]
    if gram["spoken"]:
        lines.append("Sources include speech: sentence length, fragments, sentence types and punctuation "
                     "come from the transcriber and are marked (unreliable).")
    for g, title in GROUP_TITLES.items():
        feats = {k: v for k, v in gram["features"].items() if k.split(".")[0] == g}
        if not feats:
            continue
        lines += ["", f"## {title}"]
        for k, d in feats.items():
            name = k.split(".", 1)[1]
            unit = SPECIAL_UNITS.get(k, "" if k == "texture.vocabulary_richness_mattr" else "/1k")
            flag = " (unreliable)" if unreliable(k, gram["spoken"]) else ""
            shown = list(d["items"].items())
            cap = SHORT_LISTS.get(k)
            more = f", … (+{len(shown) - cap} more)" if cap and len(shown) > cap else ""
            listing = ", ".join(f"{a} ×{b}" for a, b in (shown[:cap] if cap else shown))
            lines.append(f"- **{name.replace('_', ' ')}** {d['value']}{unit}{flag}" + (f": {listing}{more}" if listing else ""))
    return "\n".join(lines)


def run(person):
    gram, calibration = profile(person)
    textkit.write_memory(person, "grammar.json", json.dumps(gram, indent=1, ensure_ascii=False))
    textkit.write_memory(person, "grammar-units.json", json.dumps(calibration, ensure_ascii=False))
    return textkit.write_memory(person, "grammar.md", render(person, gram))


# ---------- comparing a draft ----------

def window_values(calibration, words, rng, spoken_ok):
    """Values for one stretch of the person's own writing, about `words` long, from one source."""
    sources = sorted({c["source"] for c in calibration if spoken_ok or not c["spoken"]})
    if not sources:
        return None
    by_source = {s: [c for c in calibration if c["source"] == s] for s in sources}
    weights = [sum(c["words"] for c in by_source[s]) for s in sources]
    src = by_source[rng.choices(sources, weights=weights)[0]]
    start = rng.randrange(len(src))
    picked, total = [], 0
    for c in src[start:] + src[:start]:  # wrap within the source if it runs out
        picked.append(c)
        total += c["words"]
        if total >= words:
            break
    T = {}
    for c in picked:
        for k, v in c["counts"].items():
            T[k] = T.get(k, 0) + v
    merged = {k: (Counter({"_": v}) if not k.startswith("_") else v) for k, v in T.items()}
    return values(merged)


def compare(person, draft_text, samples=300, limit=25):
    gram = json.loads(textkit.read_memory(person, "grammar.json"))
    calibration = json.loads(textkit.read_memory(person, "grammar-units.json"))
    units = split_units(draft_text)
    cache = json.loads(textkit.read_memory(person, "grammar-labels.json") or "{}")
    labels = label_units(units, dict(cache))  # drafts never write to the character's cache
    D = merge(unit_features(u, l) for u, l in zip(units, labels))
    draft = values(D)
    words = max(D.get("_words", 0), 1)

    rng = random.Random(7)
    all_windows = [window_values(calibration, words, rng, True) for _ in range(samples)]
    written_windows = [w for w in (window_values(calibration, words, rng, False) for _ in range(samples)) if w]
    rows = []
    for k, dv in draft.items():
        if k in HIDDEN or k in NOT_COMPARED or k not in gram["features"]:
            continue
        windows = written_windows if unreliable(k, gram["spoken"]) else all_windows
        if not windows:
            continue
        own = sorted(w.get(k, 0) for w in windows)
        lo, hi = own[len(own) // 20], own[min(len(own) - 1, len(own) * 19 // 20)]
        if lo <= dv <= hi:
            continue
        per_use = 1000 / words  # one more or one fewer use moves a rate by this much
        gap = (lo - dv) if dv < lo else (dv - hi)
        if k not in SPECIAL_UNITS and gap < per_use:
            continue  # less than one use away from their range is noise at this length
        spread = max(hi - lo, per_use)
        note = "add" if dv < lo else ("cut" if lo > 0 or hi > 0 else "cut: they never do this")
        rows.append((gap / spread, k, lo, hi, dv, note))
    rows.sort(key=lambda r: -r[0])
    unit = lambda k: SPECIAL_UNITS.get(k, "")  # noqa: E731
    lines = [f"Draft: {words} words. Their range: the middle 90% of {samples} stretches of their own writing "
             f"this long. Rates per 1,000 words unless marked.", "",
             "| feature | their range | draft | do |", "|---|---|---|---|"]
    lines += [f"| {GROUP_TITLES[k.split('.')[0]]} › {k.split('.', 1)[1].replace('_', ' ')} | "
              f"{lo:.1f} to {hi:.1f}{unit(k)} | {dv:.1f}{unit(k)} | {note} |" for _, k, lo, hi, dv, note in rows[:limit]]
    if not rows:
        lines.append("| nothing outside their range | | | |")

    closed = ["glue.coordinators", "glue.connectives", "glue.subordinators_cause", "glue.subordinators_concession",
              "glue.subordinators_condition", "glue.subordinators_time", "sentences_.openers",
              "verbs.modals_possibility", "verbs.modals_necessity", "verbs.modals_prediction", "modifiers.hedges",
              "modifiers.amplifiers", "modifiers.emphatics", "modifiers.downtoners", "sentences_.contractions"]
    choices = []
    for k in closed:
        theirs = gram["features"].get(k, {}).get("items", {})
        ours = D.get(k, Counter())
        never = [w for w in ours if w not in theirs]
        if never and theirs:
            choices.append(f"- {k.split('.', 1)[1].replace('_', ' ')}: the draft uses {', '.join(never)}; they never do")
    return "\n".join(lines + ["", "Word choices:"] + (choices or ["- none"]))


if __name__ == "__main__":
    character = textkit.character_arg()
    person = textkit.load(character)
    if len(sys.argv) == 3 and sys.argv[1] == "compare":
        if not textkit.read_memory(person, "grammar-units.json"):
            sys.exit(f"no grammar memory yet for {character}: run tools/grammar.py --character {character} first")
        print(compare(person, Path(sys.argv[2]).read_text()))
    elif len(sys.argv) == 1:
        print(run(person))
    else:
        sys.exit(__doc__)
