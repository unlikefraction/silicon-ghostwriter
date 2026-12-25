# Next changes

Built on 2026-10-29 as a silicon: the `s.ghostwriter` starter in `tos-starters/ghostwriter/`
(runner, six nodes and evaluator as ISI). The POC in this folder still runs the old
pipeline. This file is the design record.

Terms: **training data** is what we've learnt about the person. The **idea voice note** (or
**to write note**, when it's text) is what a piece is made from.

## 1. Clean the idea voice note instead of turning it into points
- **Now:** the idea field node reads the raw transcript and writes a brief (points, "their
  words", stance, knowledge ceiling). The points list is lossy: nuance, order and the
  person's own phrasing are gone before the first draft is written.
- **Next:** a cleaning step turns the voice note into the same text with a few things taken
  out. Everything else stays: the order, every idea and example, and how they said it.
- **Settled (2026-10-29).** Every voice note is cleaned once, before anything reads it.
  Cleaning only removes words. It never adds, rewords or fixes anything.
- **Goes:**
  - **Hesitations:** um, uh, ahh.
  - **Fillers:** "like" when it isn't comparing, "you know", "yeah", "and all".
  - **False starts:** restarts, sentences abandoned halfway, stutters ("or, or, or"), and
    self-corrections (only the corrected version stays).
  - **False sentence starts and ends:** every "So" opening a sentence, "right?" closing
    one, "So let's see".
  - **Sound tags and timestamps.**
- **Stays:** everything else, in order. That includes slips and mishearings, which a later
  node can fix, and instructions to the writer, which the idea field sees as part of what
  was said. Paragraph breaks at long pauses stay.
- **How it runs:**
  - **Code first,** for the exact patterns: hesitations, sound tags, timestamps,
    stutters, cut-off words, opening "So", closing "right?".
  - **Then the runner agent** (8), for the judgment calls: filler "like" vs comparing
    "like", "you know", "yeah", "and all", false starts, abandoned sentences,
    self-corrections. Training voice notes are cleaned with the same instructions.
  - **Code checks the agent:** every word left must appear in the raw transcript, in the
    same order. If not, the cleaning is rejected and run again.
  - **Saved once** as `clean.md` next to the transcript in `voice-notes/<name>/`, and
    reused by both writing and training.

## 2. Every node puts out content and a note
- **Settled (2026-10-29).** There is no brief. Each node takes the content in and puts
  two things out:
  - **Content:** the piece itself. It replaces the previous content, but every version is
    kept, so the history of changes can be looked up.
  - **Note:** appended to the round's notes under the node's name, with a gap between
    entries:
    ```
    ## <node name>
    <its note>

    ## <next node>
    <its note>
    ```
- **Within a round,** each node sees the content and every note written before it in that
  round. The runner's entry comes first (8).
- Node notes don't carry over from one round to the next.
- **The idea field node gets the cleaned idea voice note every round,** next to the
  content, so nothing the person said is lost as rounds go on.
- **The idea field node:** cuts repetition and tangents, adds detail where it's needed or
  useful (only what memory shows the person would say), sets certainty to match their
  ratings, and leaves the phrasing to the nodes after it.

## 3. The same cleaning for voice notes in the training data
- **Settled (2026-10-29):** training voice notes are cleaned the same way, and memory
  learns from the cleaned text. We write like the person, not speak like them.
- **Follows from that:**
  - For training, `clean.md` keeps a timestamp per paragraph, so memory quotes can still
    cite [mm:ss]. Quotes are verbatim from the cleaned text. The idea field never sees
    the timestamps.
  - Pace, pauses and hesitation counts still come from the raw transcript
    (`analysis.json`). Grammar memory stops counting speech markers (fillers,
    hesitations) from voice notes.

## 4. A round is an addition pass, then a subtraction pass
- **Settled (2026-10-29).** Every node has two modes, addition and subtraction. They're a
  general guide, not a hard rule. Each pass tells the node which one it is, in words like:
  "This is a subtraction pass. Find things that are extra and can be removed. It's
  equally good if there's nothing like that, or if you want to add something instead."
  The addition pass is the mirror of that.
- **Node order,** big to small: idea field, structure, literary, lexicon, grammar,
  AI-isms. The cleaned note is already prose, so lexicon no longer writes a first draft.
- **One round:** every node in addition mode, then every node in subtraction mode, then
  the evaluator (7).
- **From round 2:** the idea field node starts from the last round's final content, the
  evaluator's note and the cleaned idea voice note. This replaces reruns: every round
  builds on the latest final.

## 5. Training data: an exception for writing they're proud of
- **Now:** anything older than a year is left out. To use the two 2025 Substack posts I
  added `"keep": true` in `sources.json`, which makes them tier 3, "kept by request".
- **Next:** replace "keep" with "proud". A piece the person wrote can stay in the training
  data at any age if they're proud of it, and they say why. The reason is saved with the
  source in `sources.json` and shown to the nodes with it.
- **Why the reason matters:** it says what they want their writing to be, which can help
  calibrate things. To discuss later.
- **Weight (settled 2026-10-29):** third highest. Own pieces from the last 3 months
  first, inspirations second, proud pieces third, then everything else from 3 to 12
  months ago.
- **Open:** only written pieces, or voice notes too? Only old pieces, or can a recent
  piece be marked proud as well?
- **Needed from Shubham:** is he proud of the two Substack posts, and why?

## 6. A structure node
- **Settled (2026-10-29).** A new node with its own memory, learnt on its own from the
  training data. It knows how the person writes in big terms: whether they use examples
  and how often, how pieces open and close, paragraph shape, how an argument moves, how
  long pieces run.
- Today that's spread across the literary memory (its Structure section and some
  signature moves) and the idea field memory (opening and closing habits). Those move to
  the structure node.

## 7. An independent evaluator, and when to stop
- **Settled (2026-10-29).** After each round, a fresh evaluator session sees only the
  final content and up to 5 of the person's real pieces that suit this case, picked by
  the runner (8). It's
  asked how much the piece looks like it's from this person, 0 to 10, and why: what worked
  and what didn't. It's told nothing else: not that this is a check, not that a
  ghostwriter wrote it.
- Its score and its reasons go to the idea field node at the start of the next round.
- **When to stop:** keep running rounds while the score goes up. When it dips or flattens,
  run one more round. If it dips or flattens again, stop. At most 8 rounds. The final is
  the round with the highest score.
- **Made-up content is fine if it sounds like the person.** There is no separate check
  for it.
- It replaces the current evaluate node (code measures, per-node rerun notes, and
  picking the best clean round).

## 8. A runner agent
- **Settled (2026-10-29).** One agent coordinates a whole run. It:
  - **Checks the input first.** A malformed or too-thin idea voice note gets questions
    sent back to the person instead of a bad piece. Later it can learn when to ask.
  - **Cleans the idea voice note** (1) and sends it to the idea field node as the first
    message.
  - **Sets genre, length and format** from the note and the request, and writes them as
    the first entry in every round's notes, so every node sees them.
  - **Runs the passes and rounds,** and catches errors: a node that fails, returns
    something malformed, or breaks a hard rule (em dashes, markup in a plain-text genre).
  - **Picks up to 5 example pieces** for the evaluator from the training data, and sends
    the final to a fresh evaluator at the end of each round.
  - **Applies the stopping rule** (7) and hands back the best round.

## Still open
- The proud exception: does it cover voice notes and recent pieces too, and is he proud
  of the two Substack posts, and why (5)? Not blocking: until then they stay in as now.
