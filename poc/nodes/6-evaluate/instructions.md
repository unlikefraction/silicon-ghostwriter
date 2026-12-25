# Node 6: Evaluate

Checks the finished piece against the person. Code measures, an agent judges. Write mode
only; this node has no memory of its own and reads every other node's.

## Code

`evaluate.py` runs the lexicon and grammar counters over the piece and compares them with
the person's memory:
- **Lexicon coverage:** share of the piece's words found in the person's lexicon, by tier,
  and the words that aren't
- **Grammar:** the features furthest from the person's rates
- **AI-isms:** em dashes and catalog vocabulary still present
- **Markup:** title lines, bold or italics, and link syntax
- **Copied from a spoken take:** the share of the piece in runs of four or more words
  taken from the take, and the runs themselves

## Agent

Input: the piece, the code report, the brief, the person's take (spoken or written), and
every node's memory for the person.

First, check for **invented content**: any claim, fact, number, promise, prediction or
example that is in neither the brief nor the take. Rewording doesn't count, and neither do
connecting lines that say nothing new. Invented content rules a round out of being picked,
however well it scores, so list every instance.

**Their words are never a gap.** Terms, names and numbers in the brief's "Their words"
stay, whatever rate they move. With a written take, lines the piece repeats from it aren't
gaps either.

**Spoken phrasing is a gap.** The take should supply the ideas and their words, and memory
should supply the phrasing. With a spoken take, the code report lists the runs of four or
more words copied from it. Any run that isn't one of their words is speech carried into
writing: name the node that should rewrite it, and give the rewrite in the person's
written phrasing from memory.

Then judge each node:
1. **Idea field:** does certainty match the ratings? Does the piece know more than the
   person does about anything? Is the lens theirs?
2. **Lexicon:** read the code report.
3. **Grammar:** read the code report, setting aside gaps their words cause.
4. **Literary:** are their signature moves there at about their rate? Any devices they
   never use?
5. **AI-isms:** is anything left?

**Markup the format can't show is always a gap.** Check the code report's markup counts
against where the piece is published (the brief's format line, or the genre when there is
none). In a plain-text piece, any title line, bold, italics or link syntax prints as literal
symbols. Score the node that added it no higher than 6, and send it back to that node.

Score each 0 to 10 for how much it sounds like the person. Quote the weakest lines. Say
which node to rerun and what to tell it: name the earliest node that can fix each gap, and
give concrete swaps in the person's own words. If nothing needs a rerun, write `- none`.

Format:

```
# Evaluation
Invented: none
(or: Invented: "<line>"; "<line>")

| node | score | biggest gap |
|---|---|---|

## Weakest lines
- "<line>": <why it isn't them>

## Rerun
- <node>: <instruction>
```
