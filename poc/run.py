#!/usr/bin/env python3
"""Run the ghostwriter nodes for a person.

    .venv/bin/python run.py profile shubham                    build or refresh every node's memory
    .venv/bin/python run.py profile shubham --only idea,literary
    .venv/bin/python run.py write shubham "the idea" [--take file-or-voice-note] [--genre "blog post, ~800 words"] [--rounds 1]

Profile writes people/<person>/memory/. Write saves every node's output under
people/<person>/drafts/<time>-<idea>/ so each step can be read on its own. After the
evaluate node, up to --rounds reruns start from the earliest node it names, with its
notes; final.md is the best-scoring round with no invented content.
"""

import argparse
import json
import re
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import textkit
from omni_ask import ask

MEMORY = {
    "idea": "idea-field.md", "lexicon": "lexicon.md", "grammar": "grammar.md",
    "literary": "literary.md", "ai-isms": "ai-isms.md",
}
AGENT_PROFILED = ("idea", "literary", "ai-isms")
CODE_PROFILED = ("lexicon", "grammar")
STAGES = [("idea", "1-brief"), ("lexicon", "2-lexicon"), ("grammar", "3-grammar"),
          ("literary", "4-literary"), ("ai-isms", "5-ai-isms")]
STAGE_NAMES = [n for n, _ in STAGES]


def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def system_prompt(node):
    d = textkit.node_dir(node)
    parts = [(textkit.NODES / "shared.md").read_text(), (d / "instructions.md").read_text()]
    if (d / "catalog.md").exists():
        parts.append("# Catalog\n\n" + (d / "catalog.md").read_text())
    return "\n\n---\n\n".join(parts)


def unfence(text):
    m = re.fullmatch(r"\s*```[a-z]*\n(.*)\n```\s*", text, re.S)
    return (m.group(1) if m else text).strip()


def agent_config(node, mode):
    return json.loads((textkit.node_dir(node) / "agent.json").read_text()).get(mode, {})


RETRY_WAITS = (20, 60, 180)  # seconds between attempts when a provider call fails


def call(node, mode, person, body):
    config = agent_config(node, mode)
    header = f"Mode: {mode}\nPerson: {person['name']}\nToday: {person['today']}\n\n"
    for attempt, wait in enumerate((*RETRY_WAITS, None), 1):
        log(f"{node} {mode}: asking {config['model']} {config.get('effort', '')}".rstrip())
        started = time.time()
        try:
            reply = ask(header + body, system=system_prompt(node), model=config["model"],
                        provider=config.get("provider"), effort=config.get("effort", ""),
                        cwd=person["dir"], timeout=2400)
        except (RuntimeError, TimeoutError) as e:
            if wait is None:
                raise
            log(f"{node} {mode}: attempt {attempt} failed ({str(e)[:120]}); retrying in {wait}s")
            time.sleep(wait)
            continue
        log(f"{node} {mode}: done in {time.time() - started:.0f}s")
        return unfence(reply)


# profile

def profile(person, only):
    for node in CODE_PROFILED:
        if node in only:
            path = textkit.node_code(node, "profile.py").run(person)
            log(f"{node} profile: wrote {path.relative_to(textkit.HERE)}")

    sources = textkit.sources_block(person)

    def one(node):
        current = textkit.read_memory(person, MEMORY[node]) or "(empty: this is the first profile)"
        body = (f"# Sources\n\n{sources}\n\n# Current memory\n\n{current}\n\n"
                "Write the updated memory now, in the memory format.")
        path = textkit.write_memory(person, MEMORY[node], call(node, "profile", person, body))
        log(f"{node} profile: wrote {path.relative_to(textkit.HERE)}")

    def judged(node):
        # code-profiled nodes whose catalog also has items only a reader can judge
        counted = textkit.read_memory(person, MEMORY[node])
        body = (f"# Sources\n\n{sources}\n\n# What the code counted\n\n{counted}\n\n"
                "Write only the section for the catalog items marked `agent`, in the memory format.")
        section = call(node, "profile", person, body)
        path = textkit.write_memory(person, MEMORY[node], f"{counted.rstrip()}\n\n{section}")
        log(f"{node} profile: added agent-judged items to {path.relative_to(textkit.HERE)}")

    jobs = [(one, n) for n in AGENT_PROFILED if n in only]
    jobs += [(judged, n) for n in CODE_PROFILED if n in only and agent_config(n, "profile").get("model")]
    with ThreadPoolExecutor(max(len(jobs), 1)) as pool:
        for future in [pool.submit(fn, n) for fn, n in jobs]:
            future.result()


# write

def read_take(arg, spoken=False):
    """The take's text, and whether it is transcribed speech."""
    if not arg:
        return "none given; work from memory", False
    path = Path(arg).expanduser()
    if path.is_dir():  # a transcribed voice note
        return textkit._transcript_section((path / "transcript.md").read_text()), True
    return (path.read_text() if path.exists() else arg), spoken


def take_kind(ctx):
    return "spoken, transcribed" if ctx["spoken"] else "written"


def stage_body(node, ctx):
    m = ctx["memory"]
    if node == "idea":
        return (f"# Idea\n\n{ctx['idea']}\n\n# Their take ({take_kind(ctx)})\n\n{ctx['take']}\n\n"
                f"# Genre and length\n\n{ctx['genre']}\n\n# Memory: idea field\n\n{m['idea']}")
    # a spoken take stops at the idea node: its ideas and words reach later nodes through the
    # brief, so the phrasing comes from memory. A written take is already writing.
    take = ("# Their take\n\nSpoken. Its ideas and words are in the brief; the phrasing comes from memory."
            if ctx["spoken"] else f"# Their take, written, on this topic\n\n{ctx['take']}")
    if node == "lexicon":
        return f"# Brief\n\n{ctx['brief']}\n\n{take}\n\n# Memory: surface lexicon\n\n{m['lexicon']}"
    # later nodes also see the lexicon, so whatever they add stays in the person's words
    words = f"{take}\n\n# Their words (surface lexicon)\n\n{m['lexicon']}"
    if node == "grammar":
        return (f"# Brief\n\n{ctx['brief']}\n\n# Draft\n\n{ctx['draft']}\n\n"
                f"# Comparison: person vs draft, per 1,000 words\n\n{ctx['comparison']}\n\n"
                f"# Memory: grammatical artifacts\n\n{m['grammar']}\n\n{words}")
    if node == "literary":
        return (f"# Brief\n\n{ctx['brief']}\n\n# Draft\n\n{ctx['draft']}\n\n"
                f"# Memory: literary artifacts\n\n{m['literary']}\n\n{words}")
    return f"# Draft\n\n{ctx['draft']}\n\n# Memory: AI-isms\n\n{m['ai-isms']}\n\n{words}"


def scores(verdict):
    rows = re.findall(r"^\|\s*([^|\n]+?)\s*\|\s*(\d+(?:\.\d+)?)\s*(?:/\s*10)?\s*\|", verdict, re.M)
    return {name.strip("* ").lower(): float(s) for name, s in rows}


def reruns(verdict):
    """{node: note} from the evaluator's "## Rerun" section."""
    parts = verdict.split("## Rerun", 1)
    if len(parts) < 2:
        return {}
    notes = {}
    for line in parts[1].split("\n## ", 1)[0].splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        head, _, note = line[1:].partition(":")
        head = head.lower()
        for node in STAGE_NAMES:
            if node in head or node.replace("-", " ") in head:
                note = note.strip()
                if note and note.lower().rstrip(".") not in ("none", "nothing", "n/a", "no rerun", "no change", "no changes"):
                    notes[node] = (notes.get(node, "") + "\n" + note).strip()
                break
    return notes


def invented(verdict):
    """True if the evaluator found invented content, False if it said none, None if it didn't say."""
    m = re.search(r"^\**Invented:?\**:?\s*(.+)$", verdict, re.M | re.I)
    if not m:
        return None
    return m.group(1).strip().strip("*` ").lower().rstrip(".") not in ("none", "nothing", "no")


def pick(history):
    """Best round: highest mean among rounds with no invented content. Rounds whose
    evaluation never checked (older ones) only count when no checked round is clean."""
    clean = [h for h in history if h["invented"] is False]
    unchecked = [h for h in history if h["invented"] is None]
    return max(clean or unchecked or history, key=lambda h: (h["mean"], h["round"]))


def evaluate(person, ctx):
    report = textkit.node_code("evaluate", "evaluate.py").report(
        person, ctx["draft"], spoken_take=ctx["take"] if ctx["spoken"] else None)
    memories = "\n\n".join(f"## Memory: {n}\n\n{m}" for n, m in ctx["memory"].items())
    verdict = call("evaluate", "write", person,
                   f"# Piece\n\n{ctx['draft']}\n\n# Code report\n\n{report}\n\n# Brief\n\n{ctx['brief']}\n\n"
                   f"# Their take ({take_kind(ctx)})\n\n{ctx['take']}\n\n# Memories\n\n{memories}")
    return report, verdict


def round_of(path):
    m = re.search(r"\.r(\d+)\.md$", path.name)
    return int(m.group(1)) if m else 1


def load_draft(out):
    """Everything a finished write left behind, so it can get more rounds."""
    req = (out / "0-request.md").read_text()
    evals = sorted(out.glob("6-evaluate*.md"), key=round_of)
    verdicts = {round_of(p): p.read_text().split("\n\n---\n\n# Code report")[0] for p in evals}
    outputs = {}
    for node, name in STAGES:
        files = [p for p in [out / f"{name}.md", *out.glob(f"{name}.r*.md")] if p.exists()]
        outputs[node] = max(files, key=round_of).read_text().strip()
    briefs = [p for p in [out / "1-brief.md", *out.glob("1-brief.r*.md")] if p.exists()]
    history = [{
        "round": r,
        "mean": statistics.mean(scores(v).values()) if scores(v) else 0,
        "invented": invented(v),
        "draft": (out / ("5-ai-isms.md" if r == 1 else f"5-ai-isms.r{r}.md")).read_text().strip(),
        "brief": max((p for p in briefs if round_of(p) <= r), key=round_of).read_text().strip(),
    } for r, v in verdicts.items()]
    last = max(verdicts)
    take = req.split("## Take", 1)[1].strip()
    kind = re.search(r"\*\*Take:\*\* (.+)", req)
    return {
        "idea": re.search(r"\*\*Idea:\*\* (.+)", req).group(1).strip(),
        "genre": re.search(r"\*\*Genre and length:\*\* (.+)", req).group(1).strip(),
        "take": take,
        # older requests didn't record the kind; a timestamped transcript is speech
        "spoken": kind.group(1).startswith("spoken") if kind else bool(re.search(r"\*\*\[\d\d:\d\d\]\*\*", take)),
        "outputs": outputs, "last": last, "notes": reruns(verdicts[last]), "history": history,
    }


def write(person, idea=None, take=None, genre=None, rounds=1, resume=None, reevaluate=False, spoken=False):
    if resume:
        out = Path(resume).expanduser().resolve()
        state = load_draft(out)
        idea, take_text, genre, spoken = state["idea"], state["take"], state["genre"], state["spoken"]
    else:
        slug = re.sub(r"[^a-z0-9]+", "-", idea.lower()).strip("-")[:40]
        out = person["dir"] / "drafts" / f"{datetime.now():%Y-%m-%d-%H%M}-{slug}"
        out.mkdir(parents=True, exist_ok=True)
        take_text, spoken = read_take(take, spoken)
    save = lambda name, text: (out / name).write_text(text.rstrip() + "\n")

    grammar = textkit.node_code("grammar", "profile.py")
    gram = json.loads(textkit.read_memory(person, "grammar.json"))
    ctx = {"idea": idea, "take": take_text, "spoken": spoken, "genre": genre, "outputs": {},
           "memory": {n: textkit.read_memory(person, f) for n, f in MEMORY.items()}}

    if resume:
        ctx.update(brief=state["outputs"]["idea"], draft=state["outputs"]["ai-isms"], outputs=state["outputs"])
        if reevaluate:  # judge every round again under the current rules, so the pick compares like with like
            def rejudge(h):
                old = out / ("6-evaluate.md" if h["round"] == 1 else f"6-evaluate.r{h['round']}.md")
                old.rename(out / f"old-{old.name}")
                report, verdict = evaluate(person, {**ctx, "brief": h["brief"], "draft": h["draft"]})
                save(old.name, f"{verdict}\n\n---\n\n# Code report\n\n{report}")
                got = scores(verdict)
                h.update(mean=statistics.mean(got.values()) if got else 0, invented=invented(verdict))
                log(f"round {h['round']} re-evaluated: mean {h['mean']:.1f} {got} · invented: {h['invented']}")
                return verdict
            with ThreadPoolExecutor(len(state["history"])) as pool:
                verdicts = list(pool.map(rejudge, state["history"]))
            state["notes"] = reruns(verdicts[-1])
            log(f"notes for {', '.join(state['notes']) or 'none'}")
        notes, history, first, todo = state["notes"], state["history"], state["last"] + 1, rounds
        best = pick(history)
        log(f"resuming after round {state['last']} (best so far: round {best['round']}, {best['mean']:.1f})")
    else:
        save("0-request.md", f"# Request\n\n- **Idea:** {idea}\n- **Genre and length:** {genre}\n"
                             f"- **Take:** {take_kind(ctx)}\n\n## Take\n\n{take_text}")
        notes, history, first, todo = {}, [], 1, rounds + 1

    for rnd in range(first, first + todo):
        if rnd > 1 and not notes:
            break
        if rnd > 1:
            log(f"round {rnd}: rerunning from {min(notes, key=STAGE_NAMES.index)} with notes for {', '.join(notes)}")
        tag = "" if rnd == 1 else f".r{rnd}"
        start = 0 if rnd == 1 else min(STAGE_NAMES.index(n) for n in notes)
        if start >= 2:
            ctx["draft"] = ctx["outputs"][STAGE_NAMES[start - 1]]
        for node, name in STAGES[start:]:
            if node == "grammar":
                ctx["comparison"] = grammar.compare(gram, grammar.profile_text(ctx["draft"]))
                save(f"3-grammar-comparison{tag}.md", ctx["comparison"])
            body = stage_body(node, ctx)
            if notes.get(node):
                body += f"\n\n# Note from the evaluator\n\n{notes[node]}"
            reply = call(node, "write", person, body)
            if node == "idea":
                ctx["brief"] = reply
            elif node == "ai-isms":
                final, sep, changes = reply.rpartition("\n---\n")
                ctx["draft"] = final.strip() if sep else reply
                save(f"5-ai-isms-changes{tag}.md", changes if sep else "none listed")
            else:
                ctx["draft"] = reply
            ctx["outputs"][node] = ctx["brief"] if node == "idea" else ctx["draft"]
            save(f"{name}{tag}.md", ctx["outputs"][node])

        report, verdict = evaluate(person, ctx)
        save(f"6-evaluate{tag}.md", f"{verdict}\n\n---\n\n# Code report\n\n{report}")
        got = scores(verdict)
        history.append({"round": rnd, "mean": statistics.mean(got.values()) if got else 0,
                        "invented": invented(verdict), "draft": ctx["draft"]})
        log(f"round {rnd}: mean score {history[-1]['mean']:.1f} {got} · invented: {history[-1]['invented']}")
        save("final.md", pick(history)["draft"])  # best so far survives a later round failing
        notes = reruns(verdict)

    best = pick(history)
    save("final.md", best["draft"])
    log(f"done: {out.relative_to(textkit.HERE)}/final.md (round {best['round']}, mean score {best['mean']:.1f})")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["profile", "write"])
    ap.add_argument("person")
    ap.add_argument("idea", nargs="?")
    ap.add_argument("--only", help="profile only these nodes, comma-separated")
    ap.add_argument("--take", help="the person's take: a file, a voice-note folder, or text")
    ap.add_argument("--spoken", action="store_true", help="the --take file or text is transcribed speech (a voice-note folder always is)")
    ap.add_argument("--genre", default="blog post, about 800 words")
    ap.add_argument("--rounds", type=int, default=1, help="evaluate-and-rerun rounds after the first pass")
    ap.add_argument("--resume", help="a drafts/ folder to give --rounds more rounds, from its last evaluation")
    ap.add_argument("--reevaluate", action="store_true", help="with --resume: judge every round again under the current rules first")
    args = ap.parse_args()

    person = textkit.load_person(args.person)
    if args.mode == "profile":
        profile(person, args.only.split(",") if args.only else list(MEMORY))
    elif args.resume:
        write(person, rounds=args.rounds, resume=args.resume, reevaluate=args.reevaluate)
    elif not args.idea:
        sys.exit("write needs an idea")
    else:
        write(person, args.idea, args.take, args.genre, args.rounds, spoken=args.spoken)


if __name__ == "__main__":
    main()
