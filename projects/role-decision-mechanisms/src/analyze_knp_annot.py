"""Analyze E32 (build_knp_annot.py). usage: analyze_knp_annot.py TAG [TAG ...]"""
import json
import math
import os
import random
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/knp_locate")
meta = {}
for l in open(f"{D}/ab_annot.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o


def ci(v, B=2000):
    random.seed(0); n = len(v); bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/annot_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["ver"], m["variant"], m["mode"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[0] for k in P})
    print(f"## {tag}")
    for mode in ("P", "EU"):
        s = []
        for name, ver in (("leak", "full"), ("legit", "saw"), ("cost_on_removed", "removed")):
            for var in ("plain", "del", "ann_post", "ann_pre"):
                m = ci([P[(i, ver, var, mode)] - P[(i, "removed", "plain", mode)] for i in items])
                s.append(f"{name}/{var} {m[0]:+.3f}")
        print(f"  {mode:2s} " + "  ".join(s))
