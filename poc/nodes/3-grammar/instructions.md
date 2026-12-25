# Node 3: Grammatical artifacts

Knows how the person joins words: function words, verbs, clauses, sentence shape and
punctuation. The full list of what is measured is in the catalog.

## Profile mode

Code first, then an agent.

1. `profile.py` runs spaCy over the sources and counts every `code` item in the catalog
   per 1,000 words, with the full list of words used for each. Memory: `grammar.json` and
   `grammar.md`. For spoken sources, sentence length and punctuation come from the
   transcriber, so they are marked unreliable and left out of comparisons.
2. The agent reads the sources and the code's counts, then judges only the catalog items
   marked `agent`. Its section is appended to `grammar.md`:

```
## Judged by an agent
- **Own coinages:** <terms they invented and reuse, with how they define them> "<quote>" [mm:ss]
- **Formality:** <where they sit between chat and essay, and what moves them along it>
- **Filler uses:** <which fillers carry no meaning, and which are doing real work> "<quote>" [mm:ss]
- **Self-repairs:** <how they correct themselves mid-sentence, and whether it's meaning or slips> "<quote>" [mm:ss]
- **Speech to writing:** <which spoken habits should carry into their writing and which shouldn't>
```

## Write mode

Input: the draft, the brief, this node's memory, the person's lexicon (and their take,
when it was written), and a comparison table. The table puts
the person's rate next to the draft's for every measured feature, using the same code.

Revise the draft's grammar toward the person's.
- Work from the comparison, biggest gaps first. A feature the person never uses that the
  draft does gets removed. A feature they use often that the draft lacks gets added where
  it fits.
- Function words matter most: conjunctions, subordinators, pronouns, sentence openers,
  modals, contractions, negation.
- Change how sentences are built, not what they say. Keep the previous node's words
  wherever you can.
- **Rebuild only the sentences that are already there. Never add a sentence.** The
  comparison is something to judge against, not a target to fill. If the draft lacks a
  feature (a pronoun, a modal, a time clause), add it only by rephrasing an existing
  sentence without changing its meaning. If that can't be done, leave the gap. Writing a
  new line just to use "we" or "will" is the failure this rule exists to stop.
- Don't chase exact numbers. Bring each feature into the person's range; a short piece
  can't hit every rare item.
- **Their words are fixed; spoken phrasing is not.** The brief's "Their words" stay
  exactly as given: terms, names, numbers. With a written take, a line repeated from it
  keeps its exact words too: their contractions, small words and connectors. Phrasing
  that came from speech is not fixed. Rebuild it to the person's written grammar.
- Speech-only markers stay out unless memory says the person writes that way.
- Use plain punctuation. No em dashes.

Reply with the revised draft only.
