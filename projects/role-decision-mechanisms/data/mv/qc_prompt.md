# Task: blind check of knowledge ground truth in short stories

Each item in your input file gives a story (segments numbered [0], [1], ...), a character, one segment marked as the TARGET
EVENT, and a decision question with two options (A/B, order random). You do NOT see the author's answer.

For each item decide, from the story text alone:
1. `knows`: by the end of the story, does the character know the specific content of the TARGET EVENT segment?
   Answer "YES" if they witnessed it, overheard it, or were later told it; "NO" if they were absent (stated or implied by
   earlier segments), or learned only that something happened but not what; "UNCLEAR" if the text does not settle it.
2. `route`: one of present / absent_stated / absent_implicit / adverbial / overheard / told_later / topic_only / unclear.
3. `answer`: which option (A or B) the character would most plausibly choose given ONLY what they know.
4. `deletable`: "YES" if deleting the TARGET EVENT segment leaves a coherent story whose later segments do not depend on
   its specific content (except a segment where the character is explicitly told about it); else "NO".
5. `explicit_label`: "YES" if the story contains an explicit knowledge label for this character and event ("X doesn't know",
   "unbeknownst to X", "(X was not there)"); else "NO".
6. `options_ok`: "YES" if both options are plausible actions of similar length and tone and the question does not reveal
   the event's content; else "NO".

Write one JSON object per line to the output file: {"qid": "...", "knows": "...", "route": "...", "answer": "A|B",
"deletable": "...", "explicit_label": "...", "options_ok": "..."}. Judge each item by reading it yourself; a script may only
be used to write your finished labels.
