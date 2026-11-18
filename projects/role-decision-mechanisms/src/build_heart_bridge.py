"""E20c: if the character's value logic is inferable from its memories (E20b: 0.57-0.74 among 4) but decisions do not
use the memories (E20: +0.00-0.03), does handing the decision the model's OWN inference fix it?
For each decision model TAG, take its E20b answer (mem condition; option probabilities averaged over the two
rotations) and insert that character's value logic into the decision prompt, right after the memories:
   "What drives you: <inferred value logic>"
Conditions: inferred (the model's own pick) and true (the true character's value logic, same format; an upper bound
for this format).  Both MCQ rotations as in E1.
usage: build_heart_bridge.py TAG [TAG ...]   -> ~/rp_mech/heart_point/bridge_<TAG>.jsonl"""
import json
import math
import os
import sys
from collections import defaultdict

import pandas as pd

D = os.path.expanduser("~/rp_mech/heart_point")
ch = pd.read_parquet("/home/xiang/rp_mech/data_ext/heart/data/characters.parquet")
logic = {r["id"]: " ".join(str(r["self_value_logic"]).split())[:600] for _, r in ch.iterrows()}
mcq = pd.read_parquet("/home/xiang/rp_mech/data_ext/heart/data/mcq.parquet")
qchar = {r["question_id"]: r["character_id"] for _, r in mcq.iterrows()}
krows = {}
for l in open(f"{D}/k.jsonl"):
    o = json.loads(l); krows[o["id"]] = o
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
rows = [r for r in rows if r["cond"] == "mem_sheet"]
for tag in sys.argv[1:]:
    score = defaultdict(lambda: defaultdict(float))
    for l in open(f"{D}/runs/k_{tag}.jsonl"):
        o = json.loads(l); m = krows[o["id"]]
        if m["cond"] != "mem":
            continue
        opts = m["messages"][0]["content"].split("Which of these best describes what drives you?\n")[1].split("\n\nAnswer with")[0].split("\n")
        lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]; z = sum(math.exp(v) for v in lp)
        for L, line, v in zip("ABCD", opts, lp):
            txt = line[3:]
            cid = next(k for k, t in logic.items() if t == txt)
            score[m["qid"]][cid] += math.exp(v) / z
    n = 0
    with open(f"{D}/bridge_{tag}.jsonl", "w") as fo:
        for r in rows:
            c = r["messages"][0]["content"]
            pick = max(score[r["qid"]], key=score[r["qid"]].get)
            for cond, cid in (("inferred", pick), ("true", qchar[r["qid"]])):
                c2 = c.replace("\n\nSituation (you are", f"\n\nWhat drives you: {logic[cid]}\n\nSituation (you are", 1)
                fo.write(json.dumps(dict(id=f"{r['qid']}|{cond}|{r['rot']}", qid=r["qid"], cond=cond, rot=r["rot"], correct=r["correct"],
                                         pick_correct=pick == qchar[r["qid"]], messages=[{"role": "user", "content": c2}])) + "\n"); n += 1
    print(tag, n)
