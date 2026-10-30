# Grammatical artifacts

What the grammar node measures. Each item becomes a full frequency list in a person's profile:
every word or form they used, per 1,000 words. Never just the top four.

Built on two bodies of work:
- **Biber's 67 features** (*Variation Across Speech and Writing*, 1988): the standard set
  of counts that separates speech from writing and one register from another.
- **Stylometry:** the strongest authorship fingerprint is function words (the, of, but,
  if, so...), not content words. That is how the disputed Federalist Papers were
  attributed (Mosteller & Wallace, 1964), and it is what Burrows' Delta compares.

`exact` means counted by rule: punctuation, word lists, patterns. `labelled` means Sonnet
5.5 labels every sentence (its tense, voice, clauses, what an ambiguous word means) and
code counts the labels. `agent` means the grammar node judges it by reading.

## 1. Glue words (function words)
- **Coordinators** `labelled`: and, but, or, so (meaning therefore), yet, nor, &, +; and
  whether each joins phrases or clauses
- **Subordinators, by job** `labelled`: cause, concession, condition, time, purpose,
  comparison, other. The label reads the meaning: "while" can be time or concession,
  "since" time or cause.
- **Multi-word subordinators** `exact`: even though, as long as, so that, in order to
- **Connective adverbs** `exact`: however, therefore, anyway, also, plus, that said
- **Pronouns, by person** `exact`: I, we, you, he/she/they, it
- **Indefinite pronouns** `exact`: something, anyone, everything, nobody
- **Function-word vector** `exact`: frequencies of about 150 function words, for
  Delta-style comparison of a draft against the person

## 2. Verbs
- **Tense** `labelled`: past, present, future (will, going to, gonna)
- **Aspect** `labelled`: perfect (have done), progressive (am doing)
- **Voice** `labelled`: active vs passive, and the passive share of all finite verbs
- **Modals** `labelled`
  - possibility: can, could, may, might
  - necessity: must, should, need
  - prediction: will, would, shall
- **Semi-modals** `exact`: have to, need to, going to, gonna
- **Verb classes** `exact`
  - private (think, feel, know, believe)
  - public (say, tell, explain)
  - suasive (suggest, insist, recommend)
  - seem/appear
- **Existential "there"** `exact`
- **Phrasal verbs** `labelled`: figure out, pick up, log out
- **Mood** `labelled`: imperatives ("Imagine...", "Say...")
- **Questions** `labelled`; **tag questions** `exact` ("..., right?")

## 3. Nouns, adjectives, adverbs
- **Nominalisations** `labelled`: nouns made from a verb or adjective and standing in for
  one ("the implementation of"), not every noun that ends in -tion
- **Gerunds** `labelled`: -ing forms used as nouns
- **Adjectives** `labelled`: which ones, attributive ("a good writer") vs predicative ("the
  writer is good")
- **Comparatives and superlatives** `labelled`: quicker, more viral, best
- **Amplifiers** `exact`: very, really, absolutely, extremely, damn
- **Downtoners** `exact`: a bit, kind of, sort of, slightly, almost
- **Hedges** `exact`: probably, maybe, perhaps, likely, I think, I guess
- **Emphatics** `exact`: actually, just, of course, definitely, literally
- **Discourse markers** `labelled`: so, now, well, okay, anyway framing a sentence
- **Quantifiers** `exact`: a lot, many, most, all, tons

## 4. Clauses and sentences
- **What each line is** `labelled`: a sentence, a deliberate fragment, a list item, a
  heading, code or a quote. Only sentences and fragments count as prose.
- **Sentence length** `exact`: words per sentence, over prose only
- **Sentence types** `labelled`: statement, question, command, exclamation
- **Sentence openers** `exact`: first word and first two words of each sentence
- **Relative clauses** `labelled`: that, which, who, where, or none ("the post I wrote")
- **That-complements** `labelled`: kept vs dropped ("I think that it" vs "I think it")
- **Infinitives** `labelled`
- **Fragments** `labelled`: deliberate ones in running prose, not list items or headings
- **Negation** `exact`: analytic (not, n't) vs synthetic (no, nothing, never)
- **Contractions** `exact`: rate, which ones, and which forms stay open
- **Coordination** `labelled`: phrases joined ("ideas and format") vs clauses joined

## 5. Punctuation and marks (writing only)
- **Rates** `exact`: commas, colons, semicolons, parentheses
- **Dashes** `exact`: spaced hyphen, en dash, em dash
- **Other marks** `exact`: ellipses, exclamation marks, question marks
- **Quote style** `exact`: straight vs curly
- **Capitalisation** `exact`: lowercase sentence starts, ALL CAPS words
- **Numbers** `exact`: numerals vs words

## 6. Lexical texture
- **Vocabulary richness** `exact`: moving-average type-token ratio, mean word length
- **Profanity** `exact`: which words
- **Recurring phrases** `exact`: 3 to 5 word n-grams ("as a matter of fact")
- **Own coinages** `agent`: terms the person invents and reuses (a private name for a recurring idea)
- **Formality** `agent`: where the person sits between chat and essay

## Speech-only markers
Voice notes are cleaned before anything learns from them, so hesitations, filler words,
restarts and self-repairs never reach memory. Their counts stay in each voice note's
`analysis.json`, as a record of how the person talks.
