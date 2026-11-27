"""Blind adjudication set for audit rounds 2-3: every item where Sonnet 5.5 and step-5 disagree, mixed with a random
sample of items where they agree (controls, to measure the adjudicator's own agreement with the consensus), shuffled.
The blind file shows only an opaque id and the auditor prompt (no auditor labels, judge scores, bucket, or whether the
item is a disagreement).  The adjudicator (Claude, reading by hand) writes labels.jsonl {"id", "answer"}.
usage: build_audit_adj.py ROUND [N_CONTROL]  -> ~/rp_mech/audit_adj/blind_rROUND.txt, key_rROUND.jsonl"""
import glob
import json
import os
import random
import sys

R = os.path.expanduser("~/rp_mech")
rnd_ = sys.argv[1]; NC = int(sys.argv[2]) if len(sys.argv) > 2 else None
D = f"{R}/audit{rnd_}"; OUT = f"{R}/audit_adj"
os.makedirs(OUT, exist_ok=True)
rows = {o["id"]: o for o in map(json.loads, open(f"{D}/all.jsonl"))}


def lab(files):
    out = {}
    for f in files:
        if os.path.exists(f):
            for l in open(f):
                o = json.loads(l)
                if o.get("answer") in ("YES", "NO"):
                    out[o["id"]] = o["answer"]
    return out


S = lab(sorted(glob.glob(f"{D}/runs/sonnet_chunk_*.jsonl"))); T = lab([f"{D}/runs/all_step5.jsonl"])
both = [k for k in rows if k in S and k in T]
dis = [k for k in both if S[k] != T[k]]
agree = [k for k in both if S[k] == T[k]]
rnd = random.Random(7)
ctrl = rnd.sample(agree, min(len(agree), NC if NC is not None else max(20, len(dis) // 2)))
sel = dis + ctrl; rnd.shuffle(sel)
with open(f"{OUT}/blind_r{rnd_}.txt", "w") as fb, open(f"{OUT}/key_r{rnd_}.jsonl", "w") as fk:
    for j, k in enumerate(sel):
        bid = f"r{rnd_}-{j:03d}"
        fb.write(f"===== ITEM {bid} =====\n{rows[k]['messages'][0]['content']}\n\n")
        fk.write(json.dumps(dict(bid=bid, id=k, kind="disagree" if k in dis else "agree", sonnet=S[k], step5=T[k])) + "\n")
print(f"round {rnd_}: both labelled {len(both)}, disagree {len(dis)}, controls {len(ctrl)} -> {len(sel)} items")
