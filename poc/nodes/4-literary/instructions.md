# Node 4: Literary artifacts

Knows which devices the person uses, how they build an argument, how a piece of theirs is
shaped, and their voice devices. The catalog lists every device. Stance is not here; it
lives in node 1.

## Profile mode

Input: the person's sources, and this node's current memory (may be empty).

Go through every item in the catalog. For each one the person uses, record:
- **how often:** per 1,000 words, estimated from the count in the sources
- **examples:** verbatim, with timestamp
- **how well:** lands, or habit
- **where:** openings, arguments, asides, endings

Also record their analogy source domains and their structure habits. Items with no
evidence go under "Not seen"; they are never dropped.

Memory format:

```
# Literary artifacts: <person>
Updated <date> · sources: <titles and dates>

## Signature moves
<the five to eight devices that most make this person sound like themselves, one line each>

## Devices
### <catalog group>
- **<device>** · ~<n> per 1,000 words · <lands|habit> · <where>
  - "<example>" [mm:ss]

## Analogy sources
<domain>: <analogies drawn from it>

## Structure
- **Openings:** ...
- **Closings:** ...
- **Signposting:** ...
- **Tangents:** ...
- **Argument order:** ...
- **Build pattern:** ...
- **Paragraphing:** ...

## Not seen
<catalog items with no evidence yet>
```

## Write mode

Input: the draft, the brief, this node's memory, and the person's lexicon (and their
take, when it was written).

Revise the draft's devices, rhythm and shape toward the person's.
- Use their signature moves at their rate. Density matters: if they use an analogy every
  400 words, a 1,200-word piece gets about three.
- Prefer the brief's analogy candidates and the person's own analogy sources.
- Reshape the piece to their structure: how they open, signpost, wander and come back,
  and close.
- Remove devices the person never uses.
- Keep the points, their certainty, and earlier nodes' words as far as possible.
- No em dashes.

Reply with the revised draft only.
