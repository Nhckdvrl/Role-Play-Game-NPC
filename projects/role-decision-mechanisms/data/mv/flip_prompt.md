# Task: access-counterfactual story edits

You get short multi-character stories (numbered segments) and, for each story, a list of FLIPS. Each flip names a
character, a secret event (its segment `event_sid` and a summary), the character's current access route, and a TARGET
route. Your job: for each flip, write the MINIMAL edit of the story that changes ONLY whether that character gets the
event, so that the character's access becomes the target route, while everything else stays the same.

Routes:
- present: the character is in the scene and sees / hears the event.
- overheard: the character is not addressed but hears it (through a wall, a phone speaker, the next table).
- absent_stated: the story says plainly, in natural prose, that the character is elsewhere at that moment.

Rules (check every one before writing a line):
1. Change as few segments as possible (usually one or two: the event segment and/or the segment that places the
   character). Copy every unchanged segment exactly; only output the changed ones.
2. Do not change WHAT happens in the event (same actions, words, objects). Change only who is there / who can hear.
3. Do not change any other character's access to this or other events, unless unavoidable (then say so in "note").
4. Keep the story coherent: if a later segment depends on the character's whereabouts (e.g. "when Mara got back from the
   market"), edit it too so nothing contradicts the new access.
5. Natural prose only. Never write labels like "X doesn't know", "unbeknownst to X", "(X was not there)", "X now knows".
6. For target present / overheard, the character must clearly perceive the specific content (not just that something
   happened). For target absent_stated, the character must clearly not perceive it and must not be told later.
7. Each flip is independent: edit the ORIGINAL story for each flip, never a previously flipped version.

Output: exactly one JSON object per line (JSONL) to the output file you are given, one line per flip:
{"story": "<id>", "pid": "<pid>", "target_route": "<route>", "edits": {"<sid>": "<new text of that segment>", ...}, "note": ""}
If a flip is impossible without rewriting the story, output it with "edits": {} and explain in "note".
