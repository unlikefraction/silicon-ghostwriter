"""Grammatical artifacts: counts every `code` item in catalog.md with spaCy.

Rates are per 1,000 words. Every feature keeps the full list of words that made it up.
"""

import json
import math
import re
import statistics
from collections import Counter

import spacy

import textkit

_nlp = None


def nlp():
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm")
        _nlp.max_length = 3_000_000
    return _nlp


SUBORDINATORS = {
    "cause": {"because", "since", "cause", "'cause", "cos", "cuz"},
    "concession": {"although", "though", "while", "whereas", "whilst"},
    "condition": {"if", "unless", "provided", "whether"},
    "time": {"when", "whenever", "until", "till", "once", "after", "before"},
    "other": {"wherein", "whereby", "whereupon", "where", "so", "than", "like"},
}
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
FUNCTION_POS = {"ADP", "AUX", "CCONJ", "DET", "PART", "PRON", "SCONJ"}
MODALS = {
    "possibility": {"can", "ca", "could", "may", "might"},
    "necessity": {"must", "should", "ought", "need"},
    "prediction": {"will", "'ll", "wo", "would", "'d", "shall"},
}
SEMI_MODALS = ["have to", "has to", "had to", "need to", "needs to", "got to", "gotta", "going to", "gonna"]
VERB_CLASSES = {
    "private": {"think", "feel", "know", "believe", "guess", "suppose", "understand", "realize",
                "realise", "mean", "find", "imagine", "assume", "doubt", "wonder", "remember",
                "forget", "hope", "notice", "consider", "expect", "figure", "learn", "decide",
                "recognize", "conclude", "discover", "fear", "pretend"},
    "public": {"say", "tell", "explain", "mention", "argue", "claim", "ask", "describe", "write",
               "state", "admit", "complain", "agree", "announce", "declare", "report", "reply"},
    "suasive": {"suggest", "insist", "recommend", "propose", "demand", "request", "urge",
                "require", "command", "instruct"},
    "seem_appear": {"seem", "appear"},
}
AMPLIFIERS = ["very", "really", "absolutely", "extremely", "totally", "completely", "damn", "super",
              "incredibly", "highly", "deeply", "fully", "entirely", "utterly", "truly", "insanely"]
DOWNTONERS = ["a bit", "a little", "kind of", "sort of", "slightly", "somewhat", "almost", "barely",
              "hardly", "fairly", "quite", "rather", "partly", "mostly"]
HEDGES = ["probably", "maybe", "perhaps", "possibly", "likely", "i think", "i guess", "i feel",
          "i suppose", "i believe", "it seems", "apparently", "presumably", "more or less", "in a way"]
EMPHATICS = ["actually", "just", "of course", "definitely", "literally", "certainly", "clearly",
             "obviously", "indeed", "for sure", "surely"]
PARTICLES = {"well", "now", "okay", "ok", "anyway", "right", "cool", "yeah", "so", "alright", "look"}
QUANTIFIERS = ["a lot", "lots", "many", "most", "all", "every", "each", "few", "several", "plenty",
               "tons", "much", "both", "enough"]
TAGS = ["right", "you know", "okay", "yeah", "isn't it", "no", "huh"]
OPEN_FORMS = ["do not", "does not", "did not", "is not", "are not", "was not", "were not", "cannot",
              "can not", "will not", "would not", "should not", "could not", "have not", "has not",
              "i am", "it is", "that is", "there is", "we are", "they are", "you are", "i will",
              "we will", "i have", "we have", "let us"]
CONTRACTED = {"'s", "'re", "'ll", "'ve", "'d", "'m", "n't"}
PROFANITY = ("fuck", "shit", "damn", "crap", "bitch", "bastard", "bloody")
PUNCTUATION = {  # name: (shown as, pattern)
    "comma": (",", ","), "semicolon": (";", ";"), "colon": (":", ":"), "parenthesis": ("(", r"\("),
    "em_dash": ("—", "—"), "en_dash": ("–", "–"), "spaced_hyphen": (" - ", " - "),
    "ellipsis": ("…", r"…|\.\.\."), "exclamation": ("!", "!"), "question_mark": ("?", r"\?"),
    "straight_quote": ('"', '"'), "curly_quote": ("“”", "[“”]"), "slash": ("/", "/"),
}
UNRELIABLE_IN_SPEECH = {"sentences_.length", "sentences_.fragments", "sentences_.types", "punctuation"}


def phrase_counts(text, phrases):
    low = text.lower().replace("’", "'")
    out = Counter()
    for p in phrases:
        n = len(re.findall(rf"(?<![\w']){re.escape(p)}(?![\w'])", low))
        if n:
            out[p] = n
    return out


def is_hesitation(tok):
    return bool(textkit.HESITATION.fullmatch(tok.lower_))


def sentence_words(sent):
    return [t for t in sent if t.is_alpha and not is_hesitation(t)]


def profile_text(text, spoken=False):
    doc = nlp()(text)
    n = max(len(textkit.words(text)), 1)
    sents = [s for s in doc.sents if sentence_words(s)]

    def f(items, count=None):
        items = Counter(items)
        c = sum(items.values()) if count is None else count
        return {"count": c, "per_1000": round(c / n * 1000, 2), "items": dict(items.most_common())}

    toks = [t for t in doc if not t.is_space]
    low = lambda t: t.lower_.replace("’", "'")

    # glue
    glue = {"coordinators": f(low(t) for t in toks if t.pos_ == "CCONJ")}
    for job, ws in SUBORDINATORS.items():
        glue[f"subordinators_{job}"] = f(
            low(t) for t in toks
            if low(t) in ws and (t.dep_ == "mark" or t.pos_ == "SCONJ" or (t.tag_ == "WRB" and t.head.dep_ == "advcl"))
        )
    glue["subordinators_multiword"] = f(phrase_counts(text, SUBORDINATOR_PHRASES))
    glue["connectives"] = f(phrase_counts(text, CONNECTIVES))
    glue["prepositions"] = f(low(t) for t in toks if t.pos_ == "ADP")
    glue["determiners"] = f(low(t) for t in toks if t.pos_ == "DET")
    for person, ws in PRONOUNS.items():
        glue[f"pronouns_{person}"] = f(low(t) for t in toks if low(t) in ws)
    glue["indefinite_pronouns"] = f(low(t) for t in toks if low(t) in INDEFINITES)
    fw = Counter(low(t) for t in toks if t.pos_ in FUNCTION_POS)
    glue["function_words"] = f(dict(fw.most_common(300)), count=sum(fw.values()))

    # verbs
    finite = [t for t in toks if t.pos_ in ("VERB", "AUX") and "Fin" in t.morph.get("VerbForm")]
    verbs = {
        "past_tense": f(t.lemma_.lower() for t in finite if "Past" in t.morph.get("Tense")),
        "present_tense": f(t.lemma_.lower() for t in finite if "Pres" in t.morph.get("Tense")),
        "future": f(Counter(low(t) for t in toks if t.tag_ == "MD" and t.lemma_.lower() in ("will", "shall"))
                    + phrase_counts(text, ["gonna", "going to"])),
        "perfect_aspect": f(t.head.lemma_.lower() for t in toks
                            if t.lemma_.lower() == "have" and t.dep_ == "aux" and t.head.tag_ == "VBN"),
        "progressive_aspect": f(t.head.lemma_.lower() for t in toks
                                if t.lemma_.lower() == "be" and t.dep_ == "aux" and t.head.tag_ == "VBG"),
    }
    for kind, ws in MODALS.items():
        verbs[f"modals_{kind}"] = f(low(t) for t in toks if t.tag_ == "MD" and low(t) in ws)
    verbs["semi_modals"] = f(phrase_counts(text, SEMI_MODALS))
    for kind, ws in VERB_CLASSES.items():
        verbs[f"verbs_{kind}"] = f(t.lemma_.lower() for t in toks if t.pos_ == "VERB" and t.lemma_.lower() in ws)
    passives = [t.head for t in toks if t.dep_ == "auxpass"]
    verbs["passive"] = f(t.lemma_.lower() for t in passives)
    verbs["by_passive"] = f(t.lemma_.lower() for t in passives if any(c.dep_ == "agent" for c in t.children))
    active = sum(1 for t in toks if t.pos_ in ("VERB", "AUX") and any(c.dep_ == "nsubj" for c in t.children))
    verbs["passive_share_pct"] = {"count": len(passives), "per_1000": round(len(passives) / max(active + len(passives), 1) * 100, 1)}
    verbs["existential_there"] = f(low(t) for t in toks if t.tag_ == "EX")
    verbs["be_main_verb"] = f(low(t) for t in toks if t.lemma_.lower() == "be" and t.pos_ == "AUX"
                              and t.dep_ in ("ROOT", "ccomp", "advcl", "relcl", "conj", "xcomp", "csubj", "acl"))
    verbs["do_main_verb"] = f(low(t) for t in toks if t.lemma_.lower() == "do" and t.pos_ == "VERB")
    verbs["phrasal_verbs"] = f(f"{t.head.lemma_.lower()} {low(t)}" for t in toks if t.dep_ == "prt")

    imperatives, questions, tags = Counter(), Counter(), Counter()
    for s in sents:
        root = s.root
        words = [t for t in s if not t.is_punct and not is_hesitation(t)]
        lead = {"so", "just", "now", "please", "and", "okay", "ok", "then"}
        before = [t for t in words if t.i < root.i]
        if (root.tag_ == "VB" and all(low(t) in lead for t in before)
                and not any(c.dep_ in ("nsubj", "nsubjpass", "expl", "aux", "auxpass") for c in root.children)):
            imperatives[root.lemma_.lower()] += 1
        if s.text.rstrip().endswith("?"):
            questions["?"] += 1
            tail = " ".join(low(t) for t in words[-2:])
            for tag in TAGS:
                if tail == tag or tail.endswith(" " + tag):
                    tags[tag] += 1
                    break
    verbs["imperatives"] = f(imperatives)
    verbs["questions"] = f(questions)
    verbs["tag_questions"] = f(tags)

    # nouns, adjectives, adverbs
    mods = {
        "nouns": f(t.lemma_.lower() for t in toks if t.pos_ == "NOUN"),
        "nominalisations": f(t.lemma_.lower() for t in toks if t.pos_ == "NOUN" and len(t.lemma_) > 6
                             and re.search(r"(tion|sion|ment|ness|ity|ance|ence)$", t.lemma_.lower())),
        "gerunds": f(low(t) for t in toks if t.tag_ == "VBG" and t.dep_ in ("nsubj", "dobj", "pobj", "nsubjpass", "attr")),
        "adjectives_attributive": f(low(t) for t in toks if t.pos_ == "ADJ" and t.dep_ == "amod"),
        "adjectives_predicative": f(low(t) for t in toks if t.pos_ == "ADJ" and t.dep_ in ("acomp", "attr", "oprd")),
        "adjectives_all": f(low(t) for t in toks if t.pos_ == "ADJ"),
        "comparatives": f(low(t) for t in toks if t.tag_ in ("JJR", "RBR")),
        "superlatives": f(low(t) for t in toks if t.tag_ in ("JJS", "RBS")),
        "adverbs": f(low(t) for t in toks if t.pos_ == "ADV"),
        "amplifiers": f(phrase_counts(text, AMPLIFIERS)),
        "downtoners": f(phrase_counts(text, DOWNTONERS)),
        "hedges": f(phrase_counts(text, HEDGES)),
        "emphatics": f(phrase_counts(text, EMPHATICS)),
        "quantifiers": f(phrase_counts(text, QUANTIFIERS)),
    }

    # sentences
    lengths = [len(sentence_words(s)) for s in sents]
    types, openers, openers2, particles, fragments = Counter(), Counter(), Counter(), Counter(), Counter()
    for s in sents:
        root = s.root
        sub = any(t.dep_ in ("advcl", "ccomp", "relcl", "acl", "csubj") for t in s)
        coord = any(t.dep_ == "conj" and t.head == root and t.pos_ in ("VERB", "AUX") for t in s)
        types["compound-complex" if sub and coord else "complex" if sub else "compound" if coord else "simple"] += 1
        ws = [low(t) for t in s if not (t.is_punct or t.is_space or is_hesitation(t))]
        openers[ws[0]] += 1
        if len(ws) > 1:
            openers2[" ".join(ws[:2])] += 1
        if ws[0] in PARTICLES:
            particles[ws[0]] += 1
        if len(ws) > 1 and not any(t.pos_ in ("VERB", "AUX") for t in s):
            fragments[" ".join(ws[:6])] += 1
    relativizers = Counter()
    for t in toks:
        if t.dep_ == "relcl":
            rel = [c for c in t.children if c.tag_ in ("WDT", "WP", "WP$", "WRB") or c.lower_ == "that"]
            relativizers[low(rel[0]) if rel else "(no relative word)"] += 1
    relativizers += phrase_counts(text, ["in which", "of which", "the way in which"])
    that_kept, that_dropped = Counter(), Counter()
    for t in toks:
        if t.dep_ == "ccomp" and t.head.lemma_.lower() in VERB_CLASSES["private"] | VERB_CLASSES["public"]:
            kept = any(c.dep_ == "mark" and c.lower_ == "that" for c in t.children)
            (that_kept if kept else that_dropped)[t.head.lemma_.lower()] += 1
    contracted = Counter(low(t) for t in toks if low(t) in CONTRACTED and t.tag_ != "POS")
    opened = phrase_counts(text, OPEN_FORMS)
    stats = {
        "mean": round(statistics.mean(lengths), 1) if lengths else 0,
        "median": statistics.median(lengths) if lengths else 0,
        "sd": round(statistics.pstdev(lengths), 1) if lengths else 0,
        "p10": sorted(lengths)[len(lengths) // 10] if lengths else 0,
        "p90": sorted(lengths)[len(lengths) * 9 // 10] if lengths else 0,
        "max": max(lengths, default=0),
    }
    sentences = {
        "length": {"count": len(sents), "per_1000": stats["mean"], "items": stats},
        "types": f(types),
        "openers": f(openers),
        "openers_two_words": f(dict(openers2.most_common(60)), count=sum(openers2.values())),
        "discourse_particles": f(particles),
        "relative_clauses": f(relativizers),
        "that_kept": f(that_kept),
        "that_dropped": f(that_dropped),
        "infinitives": f(t.head.lemma_.lower() for t in toks if t.tag_ == "TO" and t.head.tag_ == "VB"),
        "participial_clauses": f(low(t) for t in toks if t.dep_ == "advcl" and t.tag_ in ("VBG", "VBN")
                                 and not any(c.dep_.startswith("nsubj") for c in t.children)),
        "fragments": f(fragments),
        "negation_analytic": f(low(t) for t in toks if t.dep_ == "neg"),
        "negation_synthetic": f(low(t) for t in toks if low(t) in {"no", "nothing", "none", "nobody", "nowhere", "neither", "nor"}),
        "contractions": f(contracted),
        "open_forms": f(opened),
        "contraction_share_pct": {"count": sum(contracted.values()),
                                  "per_1000": round(sum(contracted.values()) / max(sum(contracted.values()) + sum(opened.values()), 1) * 100, 1)},
        "phrasal_coordination": f(low(t) for t in toks if t.dep_ == "conj" and t.pos_ in ("NOUN", "PROPN", "ADJ", "ADV", "NUM", "PRON")),
        "clausal_coordination": f(low(t) for t in toks if t.dep_ == "conj" and t.pos_ in ("VERB", "AUX")),
        "stranded_prepositions": f(low(t) for t in toks if t.pos_ == "ADP" and t.dep_ == "prep" and not list(t.children)
                                   and (t.i + 1 >= len(doc) or doc[t.i + 1].is_punct)),
        "split_infinitives": f(low(doc[t.i + 1]) for t in toks if t.tag_ == "TO" and t.i + 2 < len(doc)
                               and doc[t.i + 1].pos_ == "ADV" and doc[t.i + 2].tag_ == "VB"),
    }

    # punctuation and marks
    punctuation = {name: f(+Counter({shown: len(re.findall(pattern, text))})) for name, (shown, pattern) in PUNCTUATION.items()}
    punctuation["lowercase_sentence_starts"] = f(Counter({"lowercase": sum(1 for s in sents if s.text.lstrip()[:1].islower())}))
    punctuation["all_caps_words"] = f(t.text for t in toks if t.is_alpha and len(t.text) >= 3 and t.text.isupper())
    punctuation["numerals"] = f(t.text for t in toks if t.like_num and t.text[:1].isdigit())
    punctuation["number_words"] = f(low(t) for t in toks if t.like_num and t.is_alpha)

    # texture
    ws = textkit.words(text)
    window = min(500, len(ws))
    mattr = (statistics.mean(len(set(ws[i:i + window])) / window for i in range(0, max(len(ws) - window, 0) + 1, 50))
             if window else 0)
    texture = {
        "vocabulary_richness_mattr": {"count": len(set(ws)), "per_1000": round(mattr, 3)},
        "mean_word_length": {"count": len(ws), "per_1000": round(statistics.mean(len(w) for w in ws), 2) if ws else 0},
        "profanity": f(w for w in ws if any(p in w for p in PROFANITY)),
        "recurring_phrases": {"count": 0, "per_1000": 0, "items": dict(textkit.ngrams(ws, limit=30))},
    }

    return {"words": n, "sentences": len(sents), "spoken": spoken, "glue": glue, "verbs": verbs,
            "modifiers": mods, "sentences_": sentences, "punctuation": punctuation, "texture": texture}


def speech_markers(person):
    hes, fillers, repeats, cutoffs, words = Counter(), Counter(), Counter(), 0, 0
    for s in person["sources"]:
        a = s["analysis"]
        if not a:
            continue
        words += a["word_count"]
        hes.update({k: v["count"] for k, v in a["hesitations"].items()})
        fillers.update(a["fillers"])
        repeats.update(a["repeats"])
        cutoffs += len(a["cutoffs"])
    if not words:
        return None
    per = lambda c: round(c / words * 1000, 2)
    return {
        "hesitations": {"count": sum(hes.values()), "per_1000": per(sum(hes.values())), "items": dict(hes.most_common())},
        "filler_words": {"count": sum(fillers.values()), "per_1000": per(sum(fillers.values())), "items": dict(fillers.most_common())},
        "doubled_words": {"count": sum(repeats.values()), "per_1000": per(sum(repeats.values())), "items": dict(repeats.most_common())},
        "cut_off_words": {"count": cutoffs, "per_1000": per(cutoffs)},
    }


def profile(person):
    spoken = any(s["spoken"] for s in person["sources"])
    text = "\n\n".join(s["plain"] for s in person["sources"])
    out = profile_text(text, spoken=spoken)
    out["updated"] = str(person["today"])
    out["speech_only"] = speech_markers(person)
    return out


GROUP_TITLES = {
    "glue": "Glue words", "verbs": "Verbs", "modifiers": "Nouns, adjectives, adverbs",
    "sentences_": "Clauses and sentences", "punctuation": "Punctuation and marks",
    "texture": "Lexical texture", "speech_only": "Speech-only markers (not carried into writing by default)",
}
SHORT_LISTS = {"glue.function_words": 80, "modifiers.nouns": 80}


def unreliable(g, name, spoken):
    return spoken and (f"{g}.{name}" in UNRELIABLE_IN_SPEECH or g in UNRELIABLE_IN_SPEECH)


def render(person, gram):
    lines = [
        f"# Grammatical artifacts: {person['name']}",
        f"Updated {gram['updated']} · {gram['words']:,} words · {gram['sentences']:,} sentences · "
        + ", ".join(f"{s['title']} ({s['date']}, tier {s['tier']})" for s in person["sources"]),
        "",
        "Rates are per 1,000 words, except where marked %. Lists are complete unless noted "
        "(full lists in grammar.json).",
    ]
    if gram["spoken"]:
        lines.append("Sources include speech: sentence length, fragments, sentence types and punctuation "
                     "come from the transcriber and are marked (unreliable).")
    for g, title in GROUP_TITLES.items():
        feats = gram.get(g)
        if not feats:
            continue
        lines += ["", f"## {title}"]
        for name, d in feats.items():
            label = name.replace("_", " ")
            unit = "%" if name.endswith("_pct") else "" if name in ("length", "vocabulary_richness_mattr", "mean_word_length") else "/1k"
            flag = " (unreliable)" if unreliable(g, name, gram["spoken"]) else ""
            items = d.get("items") or {}
            cap = SHORT_LISTS.get(f"{g}.{name}")
            shown = list(items.items())[:cap] if cap else list(items.items())
            listing = ", ".join(f"{k} {v}" if name == "length" else f"{k} ×{v}" for k, v in shown)
            more = f", … (+{len(items) - cap} more)" if cap and len(items) > cap else ""
            lines.append(f"- **{label}** {d['per_1000']}{unit}{flag}" + (f": {listing}{more}" if listing else ""))
    return "\n".join(lines)


def run(person):
    gram = profile(person)
    textkit.write_memory(person, "grammar.json", json.dumps(gram, indent=1))
    return textkit.write_memory(person, "grammar.md", render(person, gram))


CLOSED_CLASSES = ["glue.coordinators", "glue.connectives", "glue.subordinators_cause",
                  "glue.subordinators_concession", "glue.subordinators_condition", "glue.subordinators_time",
                  "glue.subordinators_other", "sentences_.openers", "verbs.modals_possibility",
                  "verbs.modals_necessity", "verbs.modals_prediction", "modifiers.hedges",
                  "modifiers.amplifiers", "modifiers.emphatics", "modifiers.downtoners", "sentences_.contractions"]


def compare(gram, draft, limit=25):
    """Markdown: the person's rates next to the draft's, biggest gaps first."""
    rows = []
    for g in ("glue", "verbs", "modifiers", "sentences_", "punctuation", "texture"):
        for name, p in gram.get(g, {}).items():
            if unreliable(g, name, gram["spoken"]) or name in ("function_words", "nouns", "adjectives_all", "adverbs", "recurring_phrases"):
                continue
            d = draft[g].get(name)
            if not d:
                continue
            pv, dv = p["per_1000"], d["per_1000"]
            score = abs(dv - pv) / (abs(pv) + 2)
            if score > 0.25:
                note = "person never does this" if pv == 0 else "add" if dv < pv else "cut"
                rows.append((score, f"{GROUP_TITLES[g].split(' (')[0]} › {name.replace('_', ' ')}", pv, dv, note))
    rows.sort(key=lambda r: -r[0])
    lines = ["| feature | person | draft | do |", "|---|---|---|---|"]
    lines += [f"| {f} | {p} | {d} | {n} |" for _, f, p, d, n in rows[:limit]]

    words = []
    for key in CLOSED_CLASSES:
        g, name = key.split(".")
        p_items = gram[g][name].get("items", {})
        d_items = draft[g][name].get("items", {})
        never = [w for w in d_items if w not in p_items]
        missing = [w for w in list(p_items)[:5] if w not in d_items]
        if never:
            words.append(f"- {name.replace('_', ' ')}: draft uses {', '.join(never)}; the person never does")
        if missing:
            words.append(f"- {name.replace('_', ' ')}: the person's favourites missing from the draft: {', '.join(missing)}")
    return "\n".join(lines + ["", "Word choices:"] + (words or ["- none"]))
