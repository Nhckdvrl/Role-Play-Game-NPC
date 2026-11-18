"""E20b: on HEART-Bench, is the character's own experience NOT INFERABLE from its memories, or inferred but not used?
(E20: memories add ~0 to decision accuracy in any format, while the profile sheet gives 0.39-0.59.)
K-style question on exactly the memories of the E1/E20 mem_sheet prompts:
  "Which of these best describes what drives you?"  options = the self_value_logic of the TRUE character and of three
  other characters (fixed random choice per question; two rotations).
Conditions: mem (the 6 retrieved memories; occupation line REMOVED so the answer cannot come from the occupation) and
occ (occupation line only, no memories) as a baseline.  If K is far above chance while decisions stay at chance, the
gap is use, not inference.
usage: build_heart_k.py OUT_DIR -> OUT_DIR/k.jsonl (score_abcd, default prefill)"""
import json
import random
import sys

import pandas as pd

out = sys.argv[1]
ch = pd.read_parquet("/home/xiang/rp_mech/data_ext/heart/data/characters.parquet")
logic = {r["id"]: " ".join(str(r["self_value_logic"]).split())[:600] for _, r in ch.iterrows()}
mcq = pd.read_parquet("/home/xiang/rp_mech/data_ext/heart/data/mcq.parquet")
qchar = {r["question_id"]: r["character_id"] for _, r in mcq.iterrows()}
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
n = 0
with open(f"{out}/k.jsonl", "w") as fo:
    for r in rows:
        if r["cond"] != "mem_sheet" or r["rot"] != 0:
            continue
        c = r["messages"][0]["content"]
        occ_line = c.split("\n")[0]
        mem = c.split("Some of your memories:\n")[1].split("\n\nSituation (you are")[0]
        true = qchar[r["qid"]]
        rng = random.Random(r["qid"])
        others = rng.sample([k for k in logic if k != true], 3)
        cand = [true] + others
        for cond, ctx in (("mem", f"Some of your memories:\n{mem}"), ("occ", occ_line)):
            for rot in (0, 1):
                order = cand[:] if rot == 0 else cand[::-1]
                rng2 = random.Random(f"{r['qid']}|{rot}"); rng2.shuffle(order)
                opts = "\n".join(f"{L}. {logic[k]}" for L, k in zip("ABCD", order))
                body = f"{ctx}\n\nWhich of these best describes what drives you?\n{opts}\n\nAnswer with the letter A, B, C or D only."
                fo.write(json.dumps(dict(id=f"{r['qid']}|{cond}|{rot}", qid=r["qid"], cond=cond, rot=rot, correct="ABCD"[order.index(true)],
                                         messages=[{"role": "user", "content": body}])) + "\n"); n += 1
print("ok", n)
