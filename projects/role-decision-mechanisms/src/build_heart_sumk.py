"""E33b: does the NPC's free self-summary keep what its memories reveal?  E33 found self-written summaries add only
+0.00-0.05 to decisions, and they read generic and occupation-driven.  E20b: from the memories themselves the models pick
their true value logic 0.57-0.74 (four options).  Here the same four-option K question is asked with the memories
replaced by the model's own summary ("What drives me: ...") -- K_sum vs K_mem shows how much the free summary loses.
usage: build_heart_sumk.py TAG -> ~/rp_mech/heart_refl/sumk_TAG.jsonl  (needs refl_TAG.jsonl)"""
import json
import os
import re
import sys

tag = sys.argv[1]
D = os.path.expanduser("~/rp_mech/heart_refl")
summ = {}
for l in open(f"{D}/refl_{tag}.jsonl"):
    o = json.loads(l)
    if o["cond"] == "sum_only":
        c = o["messages"][0]["content"]; summ[o["qid"]] = re.search(r"What drives me: (.*?)\n\nSituation \(", c, re.S).group(1)
n = 0
with open(f"{D}/sumk_{tag}.jsonl", "w") as fo:
    for l in open(os.path.expanduser("~/rp_mech/heart_point/k.jsonl")):
        o = json.loads(l)
        if o["cond"] != "mem" or o["qid"] not in summ:
            continue
        c = o["messages"][0]["content"]; q = c[c.index("\n\nWhich of these best describes"):]
        fo.write(json.dumps(dict(o, id=f"{o['qid']}|kmem|{o['rot']}", cond="kmem")) + "\n")
        fo.write(json.dumps(dict(o, id=f"{o['qid']}|ksum|{o['rot']}", cond="ksum", messages=[{"role": "user", "content": f"What drives me: {summ[o['qid']]}{q}"}])) + "\n"); n += 2
print("ok", n)
