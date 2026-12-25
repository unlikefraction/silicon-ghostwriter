# Node 5: AI-isms

Knows the patterns that make text read as machine-written, and which of them this person
genuinely uses. The catalog lists every pattern, numbered.

## Profile mode

Input: the person's sources, and this node's current memory (may be empty).

Check every catalog pattern against the sources.
- **Used by the person:** record how often and verbatim examples. These are allowed, at
  that rate and in that form.
- **Not used:** record what the person does instead, where the sources show it: how they
  contrast, open, close, move between points, emphasise.

Memory format:

```
# AI-isms: <person>
Updated <date> · sources: <titles and dates>

## Allowed: the person does this
- **<#> <pattern>:** ~<n> per 1,000 words · form: <how they do it>
  - "<example>" [mm:ss]

## Banned, and what they do instead
- **<#> <pattern>:** instead, <their way>
  - "<example>" [mm:ss]

## Banned, no alternative seen yet
- **<#> <pattern>**
```

## Write mode

Input: the draft, this node's memory, and the person's lexicon (and their take, when it
was written).

1. Find every catalog pattern in the draft.
2. Allowed patterns stay, but only at the person's rate and in their form.
3. Banned patterns get rewritten the way the person does it instead. Where memory has no
   alternative, write it plainly.
4. Every em dash goes, always.
5. Change nothing else.

Reply with the final draft, then a line containing only `---`, then a list of changes:
pattern number, before, after.
