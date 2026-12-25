# Grammatical artifacts

What pass 3 measures. Each item becomes a full frequency list in a person's profile:
every word or form they used, per 1,000 words, with dates. Never just the top four.

Built on two bodies of work:
- **Biber's 67 features** (*Variation Across Speech and Writing*, 1988): the standard set
  of counts that separates speech from writing and one register from another.
- **Stylometry:** the strongest authorship fingerprint is function words (the, of, but,
  if, so...), not content words. That is how the disputed Federalist Papers were
  attributed (Mosteller & Wallace, 1964), and it is what Burrows' Delta compares.

`code` means counted exactly with spaCy and regex. `agent` means it needs a reader.

## 1. Glue words (function words)
- **Coordinating conjunctions** `code`: and, but, or, so, yet, nor
- **Subordinators, by job** `code`
  - cause: because, since, 'cause
  - concession: although, though, even though, while
  - condition: if, unless, provided, in case
  - time: when, while, once, until, after, before
  - other: wherein, whereas, whereby
- **Connective adverbs** `code`: however, therefore, then, anyway, also, plus, besides, that said
- **Prepositions** `code`: full distribution
- **Determiners and demonstratives** `code`: the, a, this, that, these, those; "this" used as a pronoun ("this is why")
- **Pronouns, by person** `code`: I, we (inclusive vs exclusive), you, generic you, he/she/they, it, one
- **Indefinite pronouns** `code`: something, anyone, everything, nobody
- **Function-word vector** `code`: frequencies of about 300 function words, for Delta-style comparison of a draft against the person

## 2. Verbs
- **Tense** `code`: past, present, future (will, going to, gonna)
- **Aspect** `code`: perfect (have done), progressive (am doing)
- **Modals** `code`
  - possibility: can, could, may, might
  - necessity: must, should, have to, need to
  - prediction: will, would
- **Verb classes** `code`
  - private (think, feel, know, believe)
  - public (say, tell, explain)
  - suasive (suggest, insist, want)
  - seem/appear
- **Voice** `code`: active vs passive, agentless passive vs by-passive
- **Be as main verb, existential "there"** `code`
- **Pro-verb "do"** `code` ("I do", "they did")
- **Phrasal verbs** `code`: figure out, come up with, go through
- **Mood** `code`: imperatives ("Imagine...", "Say...")
- **Questions** `code`: direct, wh-, yes/no, tag questions

## 3. Nouns, adjectives, adverbs
- **Nouns** `code`: which ones; nominalisations (-tion, -ment, -ness, -ity); gerunds
- **Adjectives** `code`: which ones; attributive ("a good writer") vs predicative ("the writer is good")
- **Comparatives and superlatives** `code`: -er/-est vs more/most
- **Adverbs** `code`: which ones; place and time adverbials
- **Amplifiers** `code`: very, really, absolutely, extremely, damn
- **Downtoners** `code`: a bit, kind of, sort of, slightly, almost
- **Hedges** `code`: probably, maybe, perhaps, likely, I think, I guess
- **Emphatics** `code`: actually, just, of course, definitely, literally
- **Discourse particles** `code`: well, now, okay, anyway, right, cool
- **Quantifiers** `code`: a lot, many, most, all, tons

## 4. Clauses and sentences
- **Sentence length** `code`: mean, spread, shortest, longest
- **Sentence types** `code`: simple, compound, complex, compound-complex
- **Sentence openers** `code`: first word and phrase distribution ("So", "And", "Now", "But", "Uh")
- **Relative clauses** `code`: that, which, who, wherein; pied-piping ("the way in which")
- **That-complements** `code`: kept vs dropped ("I think that it" vs "I think it")
- **Infinitives and participial clauses** `code`
- **Fragments** `code`: verbless sentences
- **Negation** `code`: analytic (not) vs synthetic (no, nothing, never)
- **Contractions** `code`: rate, and which ones stay open
- **Coordination** `code`: phrases joined ("ideas and format") vs clauses joined
- **Stranded prepositions, split infinitives** `code`

## 5. Punctuation and marks (writing only)
- **Rates** `code`: commas per sentence; colons, semicolons, parentheses
- **Dashes** `code`: hyphen-as-dash, en dash, em dash
- **Other marks** `code`: ellipses, exclamation marks, question marks
- **Quote style** `code`: straight vs curly
- **Capitalisation** `code`: lowercase starts, ALL CAPS for emphasis
- **Numbers** `code`: numerals vs words
- **Abbreviations, slang, emoji** `code`: tbh, lol, ngl

## 6. Lexical texture
- **Vocabulary richness** `code`: type-token ratio, mean word length
- **Latinate vs plain words** `code`: utilise vs use, commence vs start
- **Profanity** `code`: which words, and where they land (mid-word, as an intensifier, at the end of a sentence)
- **Own coinages** `agent`: terms the person invents and reuses (a private name for a recurring idea)
- **Recurring phrases** `code`: 3 to 5 word n-grams ("as a matter of fact"). transcribe.py already pulls these.
- **Formality** `agent`: where the person sits between chat and essay

## Speech-only markers (measured, never copied into writing by default)
- **Hesitations** `code`: uh, um, ah, hmm. Already counted by transcribe.py.
- **Filler uses** `agent`: "like", "you know", "kind of" where they carry no meaning
- **Restarts and doubled words** `code`: "the the", "we- we"
- **Self-repairs** `agent`: "Sorry, sorry, four individual..."

Some of these may still belong in writing for a given person. A deliberate "very, very"
or a casual "like" can be voice, not noise. That call is a profile decision, and it is
the speech-to-writing question in PASSES.md.
