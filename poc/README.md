# Silicon ghostwriter (POC)

Learns how a person thinks and talks, then writes new pieces that read as theirs. An idea
passes through six nodes, like nodes in DaVinci. Each node is **instructions + agent +
memory**. The design and reasoning are in [PASSES.md](PASSES.md).

```
idea + their take
  → 1 idea field   brief: points, lens, certainty, what not to know
  → 2 lexicon      first draft, in their words
  → 3 grammar      sentence build moved toward their measured grammar
  → 4 literary     their devices, structure and voice
  → 5 ai-isms      machine tells removed, rewritten their way
  → 6 evaluate     code measures, an agent judges, names a node to rerun
  → final
```

## Layout

| path | what |
|---|---|
| `nodes/shared.md` | rules every node follows (sources, tiers, speech vs writing, replies) |
| `nodes/<n>-<name>/instructions.md` | what the node does in profile and write mode. Never about a person. |
| `nodes/<n>-<name>/catalog.md` | the full list the node works from (grammar features, devices, AI-isms, domain tree) |
| `nodes/<n>-<name>/agent.json` | the agent: which model per mode, and code where counting is exact |
| `nodes/<n>-<name>/*.py` | that code (lexicon and grammar counters, evaluator) |
| `people/<person>/sources.json` | the person's sources, dated |
| `people/<person>/memory/` | one memory file per node, built from the sources |
| `people/<person>/drafts/<time>-<idea>/` | every node's output for one piece, plus `final.md` |
| `voice-notes/<name>/` | the audio, the raw Scribe response, transcripts and delivery stats |

Agents are Claude Opus 5.5 (high effort) through Claude Code, driven by
[silicon-omni](OMNI.md). Speech-to-text is ElevenLabs Scribe v2.

## Using it

```bash
.venv/bin/python transcribe.py path/to/note.m4a --name some-name
```
Then add the note to `people/<person>/sources.json` with its date. Voice Memos files have
to be dragged into `voice-notes/` first; macOS blocks reading them in place.

```bash
.venv/bin/python run.py profile shubham
```
Builds or refreshes every node's memory from all sources. Lexicon and grammar are counted
by code in seconds. Idea field, literary and AI-isms are agents and take about three
minutes, in parallel. Run it every time a source is added.

```bash
.venv/bin/python run.py write shubham "the idea" --take voice-notes/some-name --genre "LinkedIn post, about 250 words"
```
Writes the piece. `--take` is the person on this idea (a voice-note folder, a file, or text),
however vague. It decides what the piece says: its ideas, examples, names, numbers and
their own terms. Memory decides how it's said. A spoken take (a voice-note folder, or
`--spoken`) only reaches the idea node, which passes on its ideas and its good words,
never its phrasing. A written take is already writing, so every node sees it and its
lines can be reused. `--rounds N` sets how many
times the evaluator may send the piece back (default 1). `final.md` is the best-scoring
round among those the evaluator found no invented content in: a made-up claim or promise
rules a round out, however well it scores.

```bash
.venv/bin/python run.py write shubham --resume people/shubham/drafts/<folder> --rounds 1
```
Gives a finished piece more rounds, starting from its last evaluation's notes. Add
`--reevaluate` to judge every round again first, when the evaluator's rules have changed,
so the final is picked by the same rules throughout.

## Rules the system holds to
- Nothing older than a year is used, unless its entry in `sources.json` has `"keep": true`
  (then it's tier 3, marked "kept by request"). Tier 1: own, last 3 months. Tier 2:
  inspirations. Tier 3: own, 3 to 12 months ago.
- Written sources are counted without code, block quotes (someone else's words), links or
  ascii diagrams. Agents still see the whole file.
- Spoken sources: punctuation and sentence breaks are the transcriber's, and fillers stay
  out of writing.
- Instructions never contain the person; memory always does.
- Every quote in memory is verbatim with a timestamp, and nothing is invented.
- We write like the person, not speak like them. Phrasing copied from a spoken take is
  measured by the evaluator's code and sent back.
- Em dashes are always removed.
- Markup follows where a piece is published. The brief's format line decides it. Plain-text
  genres (LinkedIn, X, email) get no title, headings, bold or link syntax, and the
  evaluator's code counts any that slip through.

## Known issues
- **Reruns aren't cumulative yet.** A rerun from node N rebuilds from node N-1's latest
  output, so fixes an earlier round made at node N and later are lost. That's why scores
  bounce between rounds. Fix: reruns revise the latest draft with the notes, and only an
  idea-node rerun rebuilds from scratch. Seen on the Time to Smile post, round 6.
- **Speech and writing are separate people.** `shubham` is learned from voice notes only,
  `shubham-writing` from written sources only (three specs and two Substack posts). Neither
  knows the other yet.
- **The evaluator can contradict itself between rounds.** On the Time to Smile post it asked
  for numerals ("5 days") in round 3, then for number words ("five days") in round 4.
