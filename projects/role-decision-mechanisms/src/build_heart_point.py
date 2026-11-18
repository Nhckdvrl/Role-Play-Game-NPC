"""E20: does the character's OWN experience reach its decision better when options are judged one at a time?
(HEART-Bench: 11 characters x 1,000 autobiographical memories, 673 four-option decisions whose distractors are other
characters' answers; E1 found memory -> decision near chance, 0.27-0.31.)  On knowledge leaks, yes/no evaluation of
one action used role-unknowable evidence LESS and the character's own experience MORE than choosing among options
(E7, E7b: self sensitivity 0.70-0.86 vs 0.35-0.52).  Here, for the same prompts as E1 (no memories / 6 retrieved
memories / profile sheet), the four-option question is replaced by one yes/no question per option:
   'Here is one possible response: "<option>"  Is this what you would do in this situation?  A. Yes  B. No'
(both letter orders); the predicted answer is the option with the highest P(yes).  The four-option prompts are
re-scored with the same scorer for a paired comparison.  Measure of experience use: accuracy gain over no memories.
usage: build_heart_point.py OUT_DIR   -> OUT_DIR/point.jsonl (PREFILL "Answer: **"), OUT_DIR/mcq.jsonl (default prefill)"""
import json
import re
import sys

out = sys.argv[1]
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
Q = "\n\nWhich of these responses is most like what you would do?\n"
n_p = n_m = 0
with open(f"{out}/point.jsonl", "w") as fp, open(f"{out}/mcq.jsonl", "w") as fm:
    for r in rows:
        if r["cond"] not in ("nomem", "mem_sheet", "profile_sheet"):
            continue
        fm.write(json.dumps(r) + "\n"); n_m += 1
        if r["rot"] != 0:
            continue
        c = r["messages"][0]["content"]
        pre, rest = c.split(Q)
        body = rest.split("\n\nAnswer with the letter")[0]
        opts = dict(re.findall(r"^([ABCD])\. (.*)$", body, re.M))
        assert len(opts) == 4, r["id"]
        for L, txt in opts.items():
            for yf in (True, False):
                a, b = ("Yes", "No") if yf else ("No", "Yes")
                msg = (f"{pre}\n\nHere is one possible response:\n\"{txt}\"\n\nIs this what you would do in this situation?\n"
                       f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
                fp.write(json.dumps(dict(id=f"{r['qid']}|{r['cond']}|{L}|{int(yf)}", qid=r["qid"], cond=r["cond"], opt=L,
                                         correct=L == r["correct"], yes_letter="A" if yf else "B",
                                         messages=[{"role": "user", "content": msg}])) + "\n"); n_p += 1
print("point", n_p, "mcq", n_m)
