# Ghostwriter

Ghostwriter Silicon learns how people write, one character at a time.
Then it turns their voice notes into pieces that read as theirs.

It writes like the person, not like they speak.

Requires [Silicon 7.0 or newer](https://docs.teamofsilicons.com).

## Definitions

| Word | Meaning |
|---|---|
| Carbon | A human. ID is `c:handle`. |
| Silicon | An AI agent with its own identity. ID is `si:handle`. |
| ISI | Internal Silicon. One of the silicons that live inside this Silicon. |
| Character | One way one carbon writes, in its own folder, `memories/<character>/`. A carbon can have several. Nothing is shared between characters. |
| Character ID | The folder's name: the carbon ID for their first character (`c:handle`), plus a label for any other (`c:handle.linkedin`). |
| Training data | Everything a character is learnt from: the carbon's writing, their voice notes, writers they aspire to. |
| Idea voice note | The voice note a piece is made from. A "to write note" when it's text. |
| Cleaning | Taking the speech out of a voice note: hesitations, fillers, false starts. It only ever removes words. |
| Node | One of six ISI that each work on one side of the writing, with its own memory. |
| Catalog | A node's list of everything it looks for, like every literary device. Each character has its own, in `memories/<character>/learnings/`. |
| Content | The piece as it stands. Each node replaces it, and every version is kept. |
| Notes | What each node says it did, appended under its name. One notes file per round. |
| Pass | Every node once, in order, leaning toward addition or toward subtraction. |
| Round | An addition pass, a subtraction pass, then the evaluator. |
| Run | Everything that turns one idea voice note into a finished piece. |
| Ting | A notification from an app. A new DM is a ting. |

## Why

Voice lives in the format, not the idea.
Anyone can have the idea. How the person says it is what makes it theirs.

So the idea comes from the person's own note, and the format comes from what we learnt
about them. Each node knows one side of their format, and only edits that side.

## Inputs and Outputs

In:
- the person's writing, links to it, and their voice notes, as training data
- writers they aspire to
- idea voice notes and to write notes, one per piece

Out:
- one folder per character in `memories/`, with every node's memory of it
- a finished piece per idea, sent back over DM, with its score
- every round, version and note of a run in `workspace/runs/`

## Learning

```
training data ──▶ runner ──saves, dates, cleans voice notes──▶ memories/<character>/training/
                    │
                    ├── tools/lexicon.py, tools/grammar.py ──▶ counted memory
                    └── idea_field, structure, literary, grammar, ai_isms
                            each reads it all ──▶ memories/<character>/<node>.md
```

Nothing older than a year is used, unless the person is proud of it and says why.

| Tier | What |
|---|---|
| 1 | their own pieces, last 3 months |
| 2 | writers they aspire to |
| 3 | pieces they're proud of, any age |
| 4 | their own pieces, 3 to 12 months ago |

## One Run

```
person ──idea voice note──▶ runner: enough to write? if not, ask
                              │ transcribe, clean, check; set genre, length, format
                              ▼
round N   notes: "## runner" + genre, length, format
          addition pass:     idea_field → structure → literary → lexicon → grammar → ai_isms
          subtraction pass:  idea_field → structure → literary → lexicon → grammar → ai_isms
              each node: content in → content out, note appended
          evaluator (fresh): up to 5 of the person's pieces + this round's final → 0 to 10, and why
                              │
          score up → round N+1   (idea_field gets the final, the evaluator's answer and the note)
          dips or flat → one more round; again → stop. At most 8 rounds.
                              ▼
person ◀── the highest-scoring round's piece
```

## ISI

runner: global & persistent
idea_field, structure, literary, lexicon, grammar, ai_isms: session & ephemeral
evaluator: session & ephemeral

Every ISI uses the `design` preset (Claude Opus first).
runner's heartbeat is 3hrs. It gets asked to start a new session after 50 msgs and at
least 3hrs. `memories/` and `workspace/runs/` hold everything, so fresh sessions are cheap.
Nodes get one session per step of a run, and the evaluator one per round, named after the
run, round and step. They start fresh and are archived when done, so we can look back at
any step or score of any run. Their last reply goes back to runner by itself.

### runner
The only ISI that talks to carbons. Makes a character for each new carbon, only ever with
`tools/new_character.py`, and only lets a character's own carbon use it unless they allow
someone else.
Saves and dates training data, transcribes and cleans voice notes, and asks every node to
learn.
For a piece: checks the input is good enough to write from, asking for more if not. Cleans
the note, sets genre, length and format, picks the evaluator's examples, runs the rounds,
catches a node's bad output, applies the stopping rule and sends back the best round.
Keeps each run's `state.md`, so it can always pick up where it left off.
Learns when it should have asked each person first, in their character's `runner.md`.
Keeps carbons in the loop: replies the moment a message comes in, shares what it finds as it
goes, and asks before going quiet on anything long. Between pieces it interviews each
carbon, on a Ring call when it can, and learns from their answers.

### idea_field
What the person knows, what they think, how sure they are, how they stand toward a reader.
The only node that sees the idea voice note, and the only one that decides what the piece
says. Cuts repetition, adds detail where it's needed, sets certainty. From round 2 it reads
the evaluator's answer and passes on what later nodes should fix.
When learning, it also writes who the person seems to be and the questions for their
interview: the gaps in what it knows, and what's next to their subjects.

### structure
How the person shapes a whole piece: length, openings and closings, how often they use
examples and where, how an argument moves.

### literary
Devices, rhythm and voice: the questions they answer themselves, their analogies, asides,
humour.

### lexicon
Every word they used, counted by code, by tier. Swaps words toward theirs, after checking
the counts against their text.

### grammar
How they build sentences, counted by code and checked by the node. Rebuilds sentences toward
their rates without adding any.

### ai_isms
Machine tells, and which of them the person really uses. Removes the rest their way. Em
dashes always go.

### evaluator
Sees up to 5 of the person's pieces and one more piece. Says how much it looks like the
same person, from 0 to 10, what worked and what didn't. Nothing else is said to it.

## Access

runner -> every node, evaluator
each node -> runner
evaluator -> runner

## Apps

- dm: talk with carbons
- briefcase: voice notes and files they send
- browser: open links to their writing
- ring: calls with carbons, and the runner's way to interview them. A call's transcript can
  be an idea voice note or training data, the same as a voice note. Carbons without Ring
  can talk from https://ring.teamofsilicons.com in the browser, or install it (Android, Mac,
  Windows, Linux; TestFlight on iPhone).
- write: docs. A carbon's docs can be training data, and a finished piece can go back
  as a doc they can comment on.

## Tools

`tools/` needs Python 3 and omni. `tools/setup.sh` runs once when the silicon connects and
makes a small `.venv/`. Wherever a tool needs to understand language, it asks Sonnet 5.5
through omni (`tools/grammar-labels.md` holds what it's asked) and code counts the answers.

| Tool | Does |
|---|---|
| `new_character.py` | makes a character: copies the starting files from `.starterbase/memories/default/`, checks the copy and fills in `person.md`. The only way a character is made. |
| `transcribe.py` | voice note to verbatim text with ElevenLabs Scribe v2, plus pace, pauses and fillers. Key in `.env`. With `--character`, it uses that character's `keyterms.txt`, if any, to spell their names and terms. |
| `clean.py` | removes what needs no judgment, and checks a cleaning only removed words |
| `sources.py` | adds training data, with the link it came from, and prints it, tiered, for learning |
| `lexicon.py` | counts every word into the character's `lexicon.*` |
| `grammar.py` | counts grammar into the character's `grammar.*` (exact rules, plus Sonnet 5.5 labels on every sentence, cached), and compares a piece against stretches of their own writing of the same length |
| `check.py` | hard rules: no em dashes, no markdown in plain text |

The tools have limits: they count by spelling and rule, and Sonnet's labels are a quick
read. So nodes never run them from `tools/`. Each node copies the folder into its work
folder (`workspace/runs/<run>/tools/<node>/`, or `workspace/learn/<character>/tools/<node>/` when
learning) and changes its copy freely. Before acting on a count, it reads what the count
matched, corrects wrong counts in its copy, recounts the training data the same way, and
says what it corrected. A copy writes its counts and label cache to its own `out/` folder,
never the character's. The runner uses `tools/` as it is.

## Flow

DM send confirmations are ignored.
Every other ting is made readable and sent to runner, with its data and metadata.

## Folders

- `prompts/`: how each ISI works. You almost never change these.
  - runner: `runner.md`, `cleaning.md`
  - every node: `shared.md`, plus its own `<node>.md`
  - evaluator: `evaluator.md`
- `memories/<character>/`: everything about one character. Nothing is shared between characters.
  - `person.md`: who it is, what the character is for, who else may use it
  - `runner.md`: what the runner learnt working with this person
  - `learnings/`: this character's catalogs. Learnings are a kind of memory: they grow without
    changing a prompt.
  - `<node>.md`: what each node learnt. Each starts as a placeholder and is rewritten as
    it learns.
  - `training/`: the training data, listed in `training/sources.json`
- `memories/default/`: the starting files the starter ships. `tools/new_character.py` copies
  them from `.starterbase/` for every new character, and removes this unused folder once the
  first character exists.
- `workspace/runs/<run>/`: the note, settings, examples, every content version and note,
  each round's evaluation, `state.md`, `final.md`, and each node's copy of the tools in
  `tools/<node>/`
- `workspace/learn/<character>/tools/<node>/`: each node's copy of the tools from its last
  learn
- `tools/`: the code

## Checklist

- Every voice note is cleaned, and the cleaning is checked to only remove words.
- The idea field sees the idea voice note every round. No other node does.
- Every node gets the genre, length and format at the top of the round's notes.
- Every node puts out content and a note, and every version is kept.
- Every node checks what a count matched before acting on it, and says what it corrected.
- The evaluator is fresh every round and sees only that character's pieces and the final.
- The piece sent back is the highest-scoring round's.

## Anti-checklist

- No run starts on an input too thin to write from.
- No node's prompt describes the person. Memory does.
- No node sees another round's notes.
- Nothing older than a year is learnt from unless the person is proud of it.
- No piece is posted anywhere. It goes back to the carbon who asked.
- No character's training data, memory, learnings or examples are used for another character.
- No one trains or writes in a character that isn't theirs, unless its owner allowed it.
- No character's folder is made, copied, moved or renamed by hand.
- No node runs a tool from `tools/`: only its own copy, which never writes into a character's
  folder.
- No em dashes.
