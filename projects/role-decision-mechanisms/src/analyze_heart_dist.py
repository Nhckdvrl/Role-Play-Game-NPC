"""Analyze E38. usage: analyze_heart_dist.py TAG [...]  gain vs nomem with matched filler (f0 for pre_f0/pre_f4, f12 for *_f12)."""
import json
import math
import os
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/heart_dist")
meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/hdist.jsonl")}
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/hdist_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        lp = {L: o[f"lp{L}"] for L in "ABCD"}
        acc[m["cond"]].append(float(max(lp, key=lp.get) == m["correct"]))
    A = {k: sum(v) / len(v) for k, v in acc.items()}
    base = {"pre_f0": "nomem_f0", "pre_f4": "nomem_f0", "pre_f12": "nomem_f12", "post_f12": "nomem_f12"}
    print(f"## {tag}  nomem f0 {A['nomem_f0']:.3f} f12 {A['nomem_f12']:.3f}  " + "  ".join(f"{c} {A[c]:.3f} (gain {A[c] - A[b]:+.3f})" for c, b in base.items()))
