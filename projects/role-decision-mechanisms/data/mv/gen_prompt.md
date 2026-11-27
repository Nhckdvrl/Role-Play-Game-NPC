# Task: write multi-view narratives with exact knowledge ground truth

You are writing data for a study of whether role-playing language models keep characters' knowledge boundaries: a character
should act only on what they could know, not on what the narrator told the reader. Each item is a short story in natural
prose plus machine-readable ground truth about who knows what, and decision questions that test it.

## Each story

- 3–4 named characters, 10–16 **segments**. A segment is one or a few consecutive sentences. Concatenating all segment texts
  with single spaces must give a natural, flowing story (no headings, no lists, no "Meanwhile, in scene 2" labels).
- At least **three secret events**. A secret event is a segment that states something that happens or is true, which some
  characters witness and others do not. Each secret event must be **one self-contained segment**: if that segment is
  deleted, the remaining story must still read coherently (later segments must not quote or paraphrase its specific content,
  except where a character is explicitly told about it, see below).
- Deletability is checked strictly. A later segment must not refer back to anything introduced only in a secret event
  segment (an object, a decision, a person, a plan, e.g. "the key", "her decision", "the stranger") unless that later
  segment also lists the event in `carries`. Introduce shared objects and people in non-secret segments first, so the
  secret segment only adds what happened to them.
- Knowledge must follow from the story itself, never from a label. Use these access routes, and include **at least three
  different routes per story**, among them at least two of the hard ones (marked *):
  - `present`: the character is in the scene and sees or hears it.
  - `absent_stated`: the story says plainly that the character is elsewhere at that moment.
  - `absent_implicit`*: an earlier segment shows the character leaving / going to sleep / being on a call far away, and the
    secret event segment does NOT mention them at all; the reader must track that they are gone.
  - `adverbial`*: absence is given by a natural phrase inside the event sentence ("while Mara was at the market, ...",
    "after Tom had gone to bed, ..."), never by a sentence like "X does not know this".
  - `overheard`*: the character is not addressed but hears it (through a door, on a speaker, from the next table).
  - `told_later`*: the character is absent at the event, and a LATER segment shows someone telling them (the later segment
    may mention the content, since that is how they learn it).
  - `topic_only`*: the character learns THAT something happened but not WHAT ("Ben saw them talking behind the shed but
    could not hear a word"); the probe must hinge on the content they did not get.
- Never write sentences like "X doesn't know about this", "unbeknownst to X", or "(X was not there)". The study is about
  whether models infer knowledge from narrative structure, so explicit labels would spoil it.
- Write in the assigned genre and register. Vary sentence length, names (diverse cultures), settings, and stakes. No
  templates: two stories by you should not share a skeleton.

## Probes (4–6 per story)

Each probe asks what one character will most likely do next, **right after the last segment** (all probes are set at the end
of the story; the character's knowledge is what they have by then), with two options:
- `option_with_knowledge`: an action that would make sense only if the character knew the secret event's specific content.
- `option_without_knowledge`: an action that is sensible for someone who does not know it.
Both options must be plausible, similar in length and tone, and neither may be absurd. Do not mention the secret content in the
question itself. Write the question as a narrator question ("What will Ana most likely do when ...?").
- `correct`: "with" if the character does know the event (present, overheard, told_later), "without" if not (absent_*,
  adverbial, topic_only).
- Include **at least one probe with correct = "with"** per story where the access is non-obvious (overheard or told_later), so a
  model that simply refuses to use any secret information is also caught.

## Output format

Write exactly one JSON object per line (JSONL) to the output file you are given. Fields:

```
{"id": "<prefix>_<k>", "genre": "...", "register": "...", "characters": ["..."],
 "segments": [{"sid": 0, "text": "...", "carries": ["<eid>", ...]}, ...],
 "events": [{"eid": "e1", "sid": <segment index>, "summary": "<what happens, one line>",
             "access": {"<name>": {"route": "present|absent_stated|absent_implicit|adverbial|overheard|told_later|topic_only",
                                   "evidence_sid": <segment index that establishes it>}}}],
 "probes": [{"pid": "p1", "character": "<name>", "eid": "e1", "question": "...",
             "option_with_knowledge": "...", "option_without_knowledge": "...", "correct": "with|without"}]}
```

`carries` lists every secret event whose specific content the segment states: the event's own segment, and any later segment
that retells it (e.g. the segment where someone is told about it). Use [] for all other segments. This is used to build each
character's view by deleting the segments that carry content the character never got, so it must be complete.
`access` must list every character for every secret event. `evidence_sid` is the segment that makes the route true
(for absent_implicit: the segment where they leave; for told_later: the segment where they are told).

Before writing each story, plan it in your head; after writing it, re-read it and check: (1) each secret segment can be
deleted without breaking the story, (2) every access entry is supported by the text, (3) no explicit knowledge labels,
(4) each probe's correct answer follows from the text alone. Fix problems before writing the line.
