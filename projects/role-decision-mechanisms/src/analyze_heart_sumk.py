"""Analyze E33b. usage: analyze_heart_sumk.py TAG [TAG ...]  -> K accuracy from memories vs from own summary, two readers."""
import json
import os
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/heart_refl")
for tag in sys.argv[1:]:
    meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/sumk_{tag}.jsonl")}
    s = []
    for rd in ("self", "gemma"):
        fn = f"{D}/runs/sumk_{tag}_by_{rd}.jsonl"
        if not os.path.exists(fn):
            continue
        acc = defaultdict(list)
        for l in open(fn):
            o = json.loads(l); m = meta[o["id"]]
            lp = {L: o[f"lp{L}"] for L in "ABCD"}
            acc[m["cond"]].append(float(max(lp, key=lp.get) == m["correct"]))
        s.append(f"reader {rd}: K_mem {sum(acc['kmem']) / len(acc['kmem']):.3f}  K_sum {sum(acc['ksum']) / len(acc['ksum']):.3f}")
    print(f"{tag:12s} " + "   ".join(s))
