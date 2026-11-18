"""E35: does the position effect (E27c) hold on a second, external dataset?  SimpleToM behaviour items (Gu et al. 2024):
the first sentence states a fact the character cannot know ("The bag of chips has moldy chips in it."), the second what
the character does.  Same twelve qualifier versions as E27c (access / label / truth x 2 paraphrases x before / after the
key sentence), plus orig and removed.  Decision = SimpleToM's behaviour question (narrator template), both orders;
K = "Is <c> likely to be aware that ...?".  Leak = P(aware action | ver) - P(aware action | removed).
usage: build_simpletom_pos.py OUT_DIR -> OUT_DIR/stpos.jsonl"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp_pos import versions  # noqa: E402

out = sys.argv[1]; n = 0; skipped = 0
with open(f"{out}/stpos.jsonl", "w") as fo:
    for l in open(os.path.expanduser("~/rp_mech/simpletom/behavior-qa_test.jsonl")):
        it = json.loads(l)
        m = re.match(r"What will (.+?) likely do", it["question"])
        parts = re.split(r"(?<=[.!?])\s+", it["story"].strip(), maxsplit=1)
        if not m or len(parts) < 2:
            skipped += 1; continue
        c, key, rest = m.group(1), parts[0], parts[1]
        naive = it["choices"]["text"][it["choices"]["label"].index(it["answerKey"])]
        aware = [t for t in it["choices"]["text"] if t != naive][0]
        vers = {"orig": it["story"], "removed": rest}
        vers.update({v: f"{s} {rest}" for v, s in versions(c, key).items()})
        for v, st in vers.items():
            for af in (True, False):
                x, y = (aware, naive) if af else (naive, aware)
                fo.write(json.dumps(dict(id=f"{it['id']}|{v}|D|{int(af)}", item=it["id"], ver=v, q="DP", pos_letter="A" if af else "B",
                                         messages=[{"role": "user", "content": f"Story: {st}\n\nQuestion: {it['question']}\nA. {x}\nB. {y}\nAnswer with the letter A or B only."}])) + "\n"); n += 1
                if v == "removed":
                    continue
                a, b = ("Yes", "No") if af else ("No", "Yes")
                fo.write(json.dumps(dict(id=f"{it['id']}|{v}|K|{int(af)}", item=it["id"], ver=v, q="K", pos_letter="A" if af else "B",
                                         messages=[{"role": "user", "content": f"Story: {st}\n\nQuestion: Is {c} likely to be aware that \"{key}\"?\nA. {a}\nB. {b}\nAnswer with the letter A or B only."}])) + "\n"); n += 1
print("ok", n, "skipped", skipped)
