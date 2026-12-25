# lens

Grep for language. lens reads text, parses it with spaCy (`en_core_web_trf`), and answers questions about its words, sentences and grammar. It never calls an LLM, keeps nothing between runs, and knows nothing about who wrote the text. Everything it uses comes in as arguments or files.

Draft reference, 2026-10-30. Nothing here is built yet.

```
lens parse     parse text once and save the result
lens find      every match of a query
lens sents     sentences that pass filters
lens words     word counts
lens phrases   runs of words that recur
lens repeats   repetition across nearby sentences
lens stats     built-in measures, per 1,000 words
lens compare   where a draft sits against a body of writing
lens diff      what changed between two versions
lens tag       the parse itself, token by token
lens sql       any SQL over the parse
lens help      query syntax, labels, measures
```

## Speed

The transformer model takes a few seconds to load and, by spaCy's own CPU benchmark, parses roughly 700 words a second. So:

- Parse a body of writing once: `lens parse training/ -o training.lens`. Later commands read `training.lens` without loading the model and answer in well under a second.
- Raw files work anywhere a `.lens` file does. lens parses them on the spot, which takes a few seconds for a 300-word draft. To run many queries on one draft, parse it once too.

A `.lens` file is an SQLite database. It records each source's path and SHA-1, and the model and its version. If a source has changed since it was parsed, lens warns on stderr.

## Input

```
lens find QUERY a.md b.md            files
lens find QUERY training/            folders, recursively (.md .markdown .txt)
lens find QUERY 'posts/*.md'         globs
lens find QUERY training.lens        parsed files
cat x.md | lens find QUERY -         stdin
lens find QUERY --text "some text"   a string
```

Inputs mix freely: `lens find QUERY training.lens draft.md`.

**Markdown.** lens reads Markdown structure and strips the markup, but remembers where every character came from, so matches point at the original `file:line:col`. Each sentence gets a block kind:

| block | what |
|---|---|
| `prose` | ordinary paragraphs |
| `heading` | `#` lines |
| `list` | list items |
| `quote` | `>` lines |
| `table` | table cells |
| `code` | fenced and indented code: kept for line numbers, never parsed |
| `meta` | front matter and HTML: never parsed |

`--block prose,list` limits any command to those blocks. By default every parsed block counts. A `.txt` file is all `prose`, with blank lines between paragraphs.

**Sentences.** The parser finds sentence ends in prose. In headings, list items and table cells, a line end always ends a sentence.

**Words.** Rates are per 1,000 words. A word is a token that isn't punctuation, whitespace or a split-off contraction. So "don't" is one word, though spaCy makes it two tokens ("do", "n't"). Numbers and emoji count as words.

## Output

Verbose by default, one block per match:

```
posts/launch.md:14:22  3f9a2c1e:4
  we got 10,000 [requests] in the first week
```

`--tags` adds each matched token's parse:

```
  requests  request  NOUN  NNS  dobj  Number=Plur
```

`3f9a2c1e:4` is the match's ID: the first 8 hex digits of the sentence's SHA-1, then the token's index within the sentence. A span is `3f9a2c1e:4-6`, and a sentence on its own is `3f9a2c1e`. An ID depends only on its sentence's text, so editing other sentences never moves it. The same sentence in two files has one ID.

These shape the output of every command that lists matches:

| flag | does |
|---|---|
| `-c`, `--count` | just the number |
| `--rate` | count per 1,000 words, with the count and the word total |
| `--by FIELD[,FIELD]` | group by `lower`, `text`, `lemma`, `pos`, `tag`, `dep`, `file`, `block` or any morph key; with `-c`, a count per group |
| `--examples N` | with `--by`, N matches under each group |
| `-l` | only the files that match, with counts |
| `-o` | only the matched words, one per line |
| `-A N`, `-B N`, `-C N` | N sentences after, before, or around each match |
| `--max N` | stop after N matches |
| `--sample N [--seed S]` | N matches at random |
| `--json` | JSON lines, one per match, every field |
| `--no-id` | leave IDs out |

Exit codes: `find` and `sents` return 0 when something matched and 1 when nothing did, as grep does. `compare` and `diff` return 0 when there's nothing to report and 1 when there is, as diff does. 2 is an error.

## Queries

### Words

Bare words match lowercase text, in order:

```
lens find 'kind of' training.lens
lens find 'here [lemma=be] the thing' training.lens    matches "here's the thing" and "here is the thing"
```

### Tokens

A token in brackets, with conditions:

```
[lemma=request]
[lemma=request & pos=VERB]
[pos=VERB & dep!=amod]
[tag=VBN | tag=VBD]
[lower=/^(kinda|sorta)$/]
[lemma=@lists/suasive.txt]
[]                                any token
```

| attribute | value |
|---|---|
| `text` | exact text, case kept |
| `lower` | lowercase text |
| `lemma` | dictionary form: "requests" → "request" |
| `pos` | universal part of speech: NOUN VERB AUX ADJ ADV PRON DET ADP CCONJ SCONJ PART INTJ NUM PROPN PUNCT SYM X |
| `tag` | Penn Treebank tag: VBD VBN VBG MD JJR … |
| `dep` | relation to its head: nsubj dobj amod advcl relcl neg prt auxpass … |
| `ent` | entity type (PERSON ORG DATE …), or empty |
| `shape` | letter shape: "Xxxx", "dd,ddd" |
| `block` | prose heading list quote table |
| morph keys | `Tense=Past`, `Aspect=Prog`, `VerbForm=Inf`, `Person=2`, `Degree=Cmp`, `VerbType=Mod` … |
| flags, no value | `first` and `last` (first or last word of its sentence), `para_first`, `stop`, `punct`, `num`, `upper`, `title` |

Values: `=` exact, `!=` not, `/regex/`, `a|b` either, `@file` any line of a list file. `lens help labels` lists every value spaCy can give, each with a plain description.

### Sequences

Tokens side by side match in order. Quantifiers work as in regex:

```
[lemma=be] [pos=ADV]* [tag=VBN]          passive, by word order
[lower=not|n't] []{1,5} [lower=but]      "not X but Y"
[first & pos=CCONJ]                      sentences opening with and, but, or
```

### Dependencies

`>` and `<` follow the parse tree instead of word order, as in Semgrex:

```
A >rel B     B is A's child by rel
A <rel B     B is A's head by rel
A > B        B is A's child by any relation
A >> B       B is anywhere below A
```

Relations in a chain all hang off the first token. Parentheses go deeper:

```
[tag=VBN] >auxpass []                         passive, from the parse
[pos=VERB] >prt []                            phrasal verbs: "pick up", "figure out"
[pos=VERB] >nsubj [lower=i] >dobj []          verbs with "i" as subject and an object
[pos=VERB] >advcl ([] >mark [lower=while])    clauses opened by "while"
```

A match covers the first token and every token the query names.

### Raw text

`-e REGEX` matches each sentence's text directly, for what tokens hide, like spacing:

```
lens find -e ' - ' training.lens      spaced hyphens used as dashes
```

### List files

One entry per line: a word, a phrase, or a bracket query. `#` starts a comment.

```
# suasive verbs (Biber 1988)
ask
command
demand
insist
[lemma=request & pos=VERB]    # the noun is common in specs
kind of                       # a phrase
```

- `@file` as the whole query matches any line. `--list FILE` does the same.
- `[lemma=@file]` inside brackets uses each line as a value, and refuses lines that are phrases or queries.

## Skip files

lens doesn't remember corrections. When a match is wrong, the caller writes its ID to a skip file and passes the file back:

```
# skip.txt
3f9a2c1e:4    # "requests" is a noun here
8b11d0aa      # whole sentence: quoting someone else
```

`--skip FILE` drops those matches from any command, counts and rates included. It can be given more than once. lens never writes this file.

## Commands

### parse

```
lens parse INPUT... -o FILE.lens [--model NAME]
```

Parses and saves. Prints the number of files, sentences and words, and the time taken.

### find

```
lens find QUERY INPUT... [output flags] [--skip FILE] [--block KINDS]
```

Every match.

```
lens find '[pos=VERB] >prt []' training.lens --by lemma -c
lens find @lists/hedges.txt draft.md --tags
lens find '[lemma=@lists/suasive.txt]' training.lens --by lemma,pos --examples 3
lens find '[Person=2]' draft.md --rate
```

### sents

```
lens sents INPUT... [filters] [output flags]
```

Sentences that pass every filter:

| filter | keeps |
|---|---|
| `--kind K` | `question`, `exclaim`, `statement`, `fragment` (no finite verb), `imperative` (bare verb, no subject) |
| `--len EXPR` | word count: `5`, `<6`, `>=30`, `10-20` |
| `--has QUERY` | sentences with a match |
| `--lacks QUERY` | sentences with none |
| `--starts QUERY`, `--ends QUERY` | a match at the start or the end |

```
lens sents training.lens --kind question -A 1       questions and the sentence after each
lens sents draft.md --len '>=35'
lens sents training.lens --starts '[lower=so]' -c
```

### words

```
lens words INPUT... [--by lower|lemma|text] [--pos P] [--min N] [--top N] [--spread]
                    [--against INPUT...] [--unknown] [--rare N]
```

Word counts, with rates. `--spread` adds the number of files each word appears in.

`--against` adds each word's count in another body of writing. `--unknown` keeps only the words it never uses, and `--rare N` the words it uses fewer than N times. This is the lexicon check:

```
lens words draft.md --against training.lens --unknown
lens words training.lens --pos ADV --top 40 --spread
```

### phrases

```
lens phrases INPUT... [-n 2-5] [--min N] [--min-files N] [--by lower|lemma|pos]
                      [--pattern QUERY] [--chunks] [--against INPUT...] [--unknown] [--top N]
```

Runs of words that recur.

- `--min-files 3` keeps phrases found in at least 3 different files. A phrase repeated inside one spec is usually its topic. One found across many pieces is usually how the writer talks.
- `--pattern` limits the shape, for example `'[pos=ADV] [pos=ADJ]'`.
- `--chunks` lists noun phrases instead.
- `--by pos` counts shapes, such as "ADV ADJ NOUN".
- `--against` and `--unknown` work as in `words`.

```
lens phrases posts/ -n 2-4 --min-files 3
lens phrases draft.md --against training.lens --unknown -n 3
```

### repeats

```
lens repeats INPUT... [--start N] [--end N] [--shape N] [--echo W] [--lemma] [--min K]
```

Repetition across nearby sentences:

- `--start N`: K or more sentences in a row that begin with the same N words (anaphora).
- `--end N`: the same at the end (epistrophe).
- `--shape N`: sentences in a row whose first N tokens have the same parts of speech (parallel structure).
- `--echo W`: content words used twice within W words.

`--min K` sets K, default 2. `--lemma` compares lemmas instead of words.

```
lens repeats draft.md --echo 40 --lemma
lens repeats training.lens --start 2 --min 3
```

### stats

```
lens stats INPUT... [--features FILE] [--only NAMES] [--per-file] [--list]
```

Built-in measures, per 1,000 words unless marked as a share or a mean. `--per-file` gives one row per file. `--list` prints every name with how it's computed. `--features` adds your own (see [Features files](#features-files)).

| group | names |
|---|---|
| size | `words` `sentences` `paragraphs` |
| sentences | `sent.len.mean` `sent.len.sd` `sent.len.p10` `sent.len.p50` `sent.len.p90` `sent.short` (5 words or fewer, share) `sent.long` (30 or more, share) `sent.question` `sent.exclaim` `sent.fragment` `sent.imperative` `sent.opens_cconj` `sent.opens_lower` (share) |
| words | `word.len.mean` `word.long` (7+ letters) `vocab.mattr` (type-token ratio over 100-word windows) `vocab.hapax` |
| parts of speech | `pos.NOUN` `pos.VERB` `pos.ADJ` `pos.ADV` `pos.PRON` … one per part of speech |
| verbs | `verb.past` `verb.present` `verb.progressive` `verb.perfect` `verb.passive` `verb.modal` `verb.future` `verb.infinitive` `verb.gerund` `verb.phrasal` |
| pronouns | `pron.i` `pron.we` `pron.you` `pron.third` `pron.it` |
| clauses | `clause.relative` `clause.adverbial` `clause.complement` `clause.coord` `tree.depth.mean` `dep.dist.mean` |
| other | `neg` `contraction` `num.digits` `num.words` `case.lower_i` `case.caps` `emoji` |
| punctuation | `punct.comma` `punct.period` `punct.dash` `punct.hyphen_spaced` `punct.colon` `punct.semicolon` `punct.paren` `punct.quote` `punct.ellipsis` `punct.exclaim` `punct.question` |

### compare

```
lens compare DRAFT --against INPUT... [--features FILE] [--no-builtin]
             [--unit window|file] [--windows 300] [--band 90] [--min-gap 1]
             [--all] [--show] [--seed S]
```

Where a draft sits against a body of writing. For each measure, lens takes samples of that writing the same length as the draft, finds the middle 90% of their values, and lists the measures where the draft falls outside.

- `--unit window` (default): stretches with the draft's word count, starting at sentence boundaries. A stretch never crosses a file boundary and never wraps around. If fewer than 50 fit, lens says so and suggests `--unit file`.
- `--unit file`: each file is one sample. This suits many short posts near the draft's length.
- `--band 90`: how much of the middle counts as in range.
- `--min-gap 1`: ignore a gap smaller than one occurrence in the draft.
- `--show`: under each flagged measure, the draft's matches, with IDs.
- `--all`: every measure, flagged or not.
- `--no-builtin`: only the measures in `--features`.

lens compares against whatever it's given. To compare a post against posts only, pass only posts.

```
lens compare draft.md --against posts/ --features grammar.features --show
```

```
measure            draft   middle 90%      median
verb.passive       13.3    0.0 – 6.1       2.4      high
pron.you           20.0    0.0 – 12.5      4.2      high
sent.opens_lower   0%      31% – 100%      83%      low
```

### diff

```
lens diff OLD NEW [--stats] [--features FILE]
```

Sentences removed (`-`), added (`+`) and changed (`~`, with the changed words marked). `--stats` adds every measure before and after.

### tag

```
lens tag INPUT... [--id ID] [--cols COLS] [--tree]
```

The parse, one token per line: index, text, lemma, pos, tag, dep, head and morph. `--id` shows one sentence and `--tree` draws its dependency tree. This is how to check why something matched.

```
lens tag training.lens --id 3f9a2c1e --tree
lens tag --text "the evidence that demands an explanation"
```

### sql

```
lens sql "SELECT …" INPUT...
```

For anything the query language can't say. The tables:

```
files   (file_id, path, sha1, words)
paras   (para_id, file_id, block, line)
sents   (sent_id, para_id, file_id, idx, text, words, block, line)
tokens  (sent_id, i, text, lower, lemma, pos, tag, dep, head, morph, ent, is_word, line, col)
```

```
lens sql "SELECT lemma, COUNT(*) n FROM tokens WHERE dep='ROOT' AND pos='VERB'
          GROUP BY lemma ORDER BY n DESC LIMIT 20" training.lens
```

### help

```
lens help query      the query language, with examples
lens help labels     every pos, tag, dep and morph value, each with a plain description
lens help stats      the same as lens stats --list
```

## Features files

For `stats` and `compare`. One measure per line: a name, then either a query, counted per 1,000 words, or `stat:` and a built-in name.

```
# grammar.features
hedges          @lists/hedges.txt
suasive         [lemma=@lists/suasive.txt & pos=VERB & dep!=amod]
phrasal         [pos=VERB] >prt []
while_clause    [pos=VERB] >advcl ([] >mark [lower=while])
passive         stat:verb.passive
```

## On every command

| flag | does |
|---|---|
| `--block KINDS` | only these blocks |
| `--skip FILE` | drop these matches; repeatable |
| `--model NAME` | spaCy model; default `en_core_web_trf` |
| `--json` | machine-readable output |
| `--no-color` | plain text; the default when output isn't a terminal |

## Example: fixing an overcounting list

The old suasive-verb list counted "command" and "required" as verbs. Opus checks it like this. The output below shows the shape, not real numbers.

```
lens parse training/ -o training.lens
lens find '[lemma=@suasive.txt]' training.lens --by lemma,pos -c
```

```
19  command   NOUN
 9  require   VERB
 8  request   NOUN
 …
```

```
lens find '[lemma=require]' training.lens --tags
```

"command" is never a verb here. Most of the "require" matches are "required top level keys", a verb form used as an adjective (`dep=amod`). Opus rewrites its measure as a query:

```
[lemma=@suasive.txt & pos=VERB & dep!=amod]
```

It reads the remaining matches one by one with `--tags`. Each one that's still wrong goes into `skip.txt` with a reason, and the count is then right:

```
lens find '[lemma=@suasive.txt & pos=VERB & dep!=amod]' training.lens --skip skip.txt --rate
```

## Open

- **Language.** `en_core_web_trf` runs only in Python, so lens would be a Python CLI, though `understanding.md` says Rust. A Rust query engine over `.lens` files could come later. At 10,000 to 100,000 words, Python answers from a `.lens` file in well under a second.
- **Default blocks.** Should headings and list items count toward rates by default, or only prose?
- **Duplicate sentences** share an ID, so one skip line drops every copy. That's fine for training text.
