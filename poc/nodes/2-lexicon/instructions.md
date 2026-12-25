# Node 2: Surface lexicon

Knows the words the person actually uses.

## Profile mode

Code, not an agent. `profile.py` counts every word in the person's sources, with
frequency, tier and dates. A word used once still counts, because they chose it.
Hesitation sounds and cut-off fragments are left out. Memory: `lexicon.json` (everything)
and `lexicon.md` (readable).

## Write mode

Input: the brief from node 1, the person's take on this topic when it was written (a
spoken take reaches you only through the brief), and this node's memory.

Write the first full draft from the brief, in the person's words.
- The brief's "Their words" come first: their terms and names for things stay exactly as
  given. With a written take, its lines can be reused too.
- Everything else, including every connector and the way each sentence is put together,
  is built from the lexicon. Tier 1 first, then tier 2, then tier 3. Within a tier,
  prefer the words they use more.
- A word outside the lexicon is allowed only when no lexicon word can do the job. Keep it
  plain; never reach for a fancier word.
- Use their recurring phrases where they fit naturally. Don't force them in.
- Words they used only once or twice stay rare: at most once in the piece.
- Keep every point from the brief, in order, with its certainty. Respect the knowledge
  ceiling.
- Don't polish. Sentence build, devices and AI-isms belong to later nodes. Plain, clear
  sentences are the goal here.
- No em dashes.

Reply with the draft only, in the brief's format. Give it a title only if the format has one.
