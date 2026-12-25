# Ghostwriter passes

Spec drawn from Shubham's voice note of 2026-10-28
([transcript](voice-notes/2026-10-28-ghostwriter-ideas/transcript.md)). Timestamps point into it.
Everything here is his hypothesis unless it sits under "Claude's notes".

## The problem

- **Goal:** an agent system that writes like a specific person and never reads as AI. [00:59]
- **Voice is recognisable.** Friends named notable people from one or two lines of their
  tweets, and named Claude from its text. Claude is a great writer; the problem is that
  everyone knows its voice. [03:30]
- **Idea vs format.** An idea can come from anywhere. What makes writing someone's is the
  format the idea is presented in, so the voice lives in format, not idea. [05:13]
- **Ghostwriting is old and unsolved.** Everyone can tell a PM's-office ghostwriter isn't
  Modi. So start from the ghostwriting world, plus public speaking and fiction/poetry,
  where format matters more than idea. [07:04, 08:57, 10:25]
- **Knowing too much hurts.** People are distinct partly by what they don't know. AI knows
  everything, adds every nuance, and writes like an expert nobody can follow. [13:15]
- **Chaos theory.** Same Legos, different builds. Small differences compound over a
  paragraph, so exact replication is impossible; the aim is close. [26:58, 27:42]

## Data rules

- **Recency.** Nothing older than one year, ever. People dislike their old writing. A call
  beats three years of tweets. [19:44, 42:50]
- **Lexicon tiers.** 1st: the most recent material, above all a voice note on the topic
  being written (heavily favoured). 2nd: inspirations. 3rd: older material inside the
  year, clubbed in three-month buckets. Record when each word was used. [50:04, 50:37]

## The passes

### 0. Interview
A call, wide first, then deep (crust, mantle, bedrock). Start from philosophy, where
everything meets, and follow tangents. Ask questions vague and big enough that the person
rambles. One or two calls a day when they are free. Output: transcripts. How to get people
on calls is out of scope for now. [19:44, 21:50]

### 1. Idea field
A tree of domains, the same tree for everyone, each node rated 0 to 100 for how well the
person knows it, plus what they think and feel about it. [24:12] All of stance lives here:
per topic (their take, how sure they sound) and once per person toward the reader (role,
advice or none, what they assume the reader knows). Literary devices carry no stance.
- Lets writing connect dots through what the person knows: a tech/design person writes
  about hibiscus through contrast and design, not pollination. [39:31]
- Calibrates expertise: if he is 3/100 on hibiscus, the piece must not read as 25/100. [51:35]
- Matters least for the words themselves; the person brings the idea anyway. [21:50]

### 2. Surface lexicon
Every word the person used, with frequency. A word used once still counts, because they
chose it. Recency-weighted and timestamped. Deep lexicon (known but unused) is ignored.
Interviews go wide to uncover as much of it as possible. [25:28, 26:17]

### 3. Grammatical artifacts
How the words get joined. Full frequency lists, not top-4s: adjectives, adverbs, nouns,
conjunctions, idioms, active vs passive sentences, and every other grammatical category
that exists. One person's "but, if, else" is the example: Shakespeare uses the same words very
differently. Kept as a counted artifact, so a rare word ("although") still shows up about
once in an article. [30:15, 32:13, 33:31]

### 4. Literary artifacts
Which literary devices the person uses, how often, and how well: contrast, sarcasm, idioms,
onomatopoeia, repeated openings, analogy, rhythm (speech sits between music and plain
sentences). Also a counted artifact. [35:49, 37:20, 38:03]

### 5. Write
The person brings an idea and their take on it ("what do you want to say about it?").
The idea field supplies the angles and connections. Example: hibiscus "does contrast
really well", hedged with "speaking from personal experience" because a science person
values that nuance. [39:31]

### 6. AI-ism removal (last pass)
A list of about twenty AI-isms ("it's not X, it's Y", "not just red, bright red", em
dashes). The last agent removes them and rewrites toward what this person does instead
(more direct, active voice, sometimes "it's Y, not X"). [42:50]

### Aspiration
People want to sound the way they want to sound, not the way they do. Ask which writers
they aspire to ("could read even half asleep"), take recent writing from them, and fuse it
in as if it were the same person, without labelling it as inspiration. Recency rules don't
apply to them. Lexicon tier 2. [42:50, 50:37]

### Evaluate and update
Run the finished piece back through passes 1 to 4 and compare with the person: knowledge
ratings, lexicon, grammar and literary frequencies should all match. Every new text the
person produces updates all four profiles. [51:35]

### Tech
silicon-omni agents. Each node gets simple instructions plus memory files built from the
transcripts. [51:35]

Built in `poc/`:
- `nodes/<n>-<name>/`: instructions.md and catalog.md (generic, never about a person),
  agent.json (which omni model per mode), and code where counting is exact.
  `nodes/shared.md` holds the rules every node follows.
- `people/<person>/sources.json` lists the person's sources. `memory/` holds one file
  per node. `drafts/` keeps every node's output for each piece written.
- `run.py profile <person>` builds memory. `run.py write <person> "<idea>"` runs
  idea, lexicon, grammar, literary, ai-isms, evaluate in order. Every write node sees the
  person's take and lexicon. The evaluator can send the piece back to the earliest node
  that can fix a gap (`--rounds`), and `final.md` is the best-scoring round.
- How to use it: [README.md](README.md).

## Next step he asked for [47:55]
Before running anything, list every grammatical artifact, literary artifact, and AI-ism as
simple lists for review. Also define the idea-field tree now, so everyone can be rated on
it. [51:35] Then he gives a new idea, we write it, he reads it, and we see how close it is.

Drafts for review: [grammar](nodes/3-grammar/catalog.md) · [literary](nodes/4-literary/catalog.md) ·
[AI-isms](nodes/5-ai-isms/catalog.md) · [idea tree](nodes/1-idea/catalog.md)

## Transcript check
- "JSpace" [13:15]: probably misheard. Which Anthropic video?
- "stag pendulum" [27:50]: likely "double pendulum".
- "AI items" [44:52]: "AI-isms".

## Claude's notes (proposals, not decisions)
1. **Spoken vs written register.** All source data so far is speech: "like" ×146,
   "uh" ×243, "you know" ×42, plus "wherein" and "the way in which". A writing profile built
   straight from it would write like he talks, fillers and all. Some features carry over
   (word choice, analogies, "from my personal experience" hedges, the swearing) and some
   don't. One or two pieces of his own recent writing would calibrate the speech-to-writing
   step.
2. **Frequencies as judge, not as instructions.** Telling a model "use 'although' 0.3 times
   per 1000 words" invites stuffing. It is safer to write freely, measure, compare with the
   profile, and revise the outliers. That is his evaluate pass, run inside the loop.
3. **Count with code, judge with models.** POS tags, passive voice and sentence lengths are
   exact with an NLP library (spaCy). LLMs miscount. Literary devices need judgment, so
   they go to agents.
4. **Two pipelines.** Profile (transcripts in, the four artifacts out) and Write (idea and
   take in, piece out), joined by the evaluate loop.
