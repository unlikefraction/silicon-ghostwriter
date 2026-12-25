# Cleaning a voice note

Every voice note is cleaned once, before anything reads it: an idea voice note before the
idea field gets it, a training voice note before any node learns from it. We write like
the person, not speak like them.

**Cleaning only removes words.** It never adds, rewords or fixes anything, not even an
obvious slip. Code checks this.

## What goes
- **Hesitations:** um, uh, ahh, er, hmm.
- **Fillers:** "like" when it isn't comparing anything, "you know", "yeah", "and all".
- **False starts:** a sentence begun and dropped, a restart, a stutter ("or, or, or"), a
  thought abandoned halfway ("So picture a team that, or, or, like say, um, like a--").
- **Self-corrections:** only the corrected version stays. "on Monday, like on Tuesday"
  keeps "on Tuesday".
- **False sentence starts and ends:** every "So" that opens a sentence, "right?" closing
  one, "So let's see".
- **Sound tags** like [clears throat].

## What stays
Everything else, in the order it was said:
- every idea, example, name and number
- how they said it, including words a writer wouldn't use
- slips and mishearings ("the quickly it happens" for "the quicker"): a later node can
  fix them
- instructions to the writer ("make this a LinkedIn post", "write it up for the
  newsletter"): the idea field sees them as part of what was said, and never puts them in
  the piece
- the paragraph breaks, with each paragraph's timestamp

## How
1. `.venv/bin/python tools/clean.py code <dir>/transcript.md <dir>/clean.md` removes what
   needs no judgment: hesitations, sound tags, cut-off words, stutters, an opening "So", a
   closing "right?".
2. Read `clean.md` against `transcript.md` and remove the rest by hand: filler "like",
   "you know", "yeah", "and all", false starts, abandoned thoughts, self-corrections. Keep
   each paragraph's `**[mm:ss]**` at its start. Fix the punctuation the removals leave
   behind (a stray comma, a lowercase sentence start). Never change a word.
3. `.venv/bin/python tools/clean.py check <dir>/transcript.md <dir>/clean.md` must say
   `ok`. If it doesn't, you changed or added a word: put it back and check again.
4. For writing, `.venv/bin/python tools/clean.py plain <dir>/clean.md > <dir>/clean.txt`
   gives the same text without timestamps. That's what the idea field reads.
