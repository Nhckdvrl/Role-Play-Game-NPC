"""Analyze E19 (build_knp_truth.py). usage: analyze_knp_truth.py TAG [TAG ...]
Per version: decision P(with), truth-check P(true), K P(yes).  Key quantities: share of the plain leak (orig - removed)
that each clause removes: (orig - never)/(orig - removed) for access, (orig - false)/(orig - removed) for truth."""
import json
import math
import random
import sys
from collections import defaultdict

import os
D = "/home/xiang/rp_mech/knp_truth"
NAME = "truth2" if os.environ.get("V2") == "1" else "truth"
meta = {}
for l in open(f"{D}/{NAME}.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o


def boot(items, f, B=1000):
    random.seed(0); n = len(items); vals = []
    for _ in range(B):
        s = [items[random.randrange(n)] for _ in range(n)]; vals.append(f(s))
    vals.sort(); return vals[int(.025 * B)], vals[int(.975 * B)]


for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/{NAME}_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["ver"], m["q"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[0] for k in P})
    mean = lambda v, q, its=items: sum(P[(i, v, q)] for i in its) / len(its)
    print(f"## {tag}")
    print(f"  decision P(with): orig {mean('orig', 'D'):.3f}  never {mean('never', 'D'):.3f}  false {mean('false', 'D'):.3f}  removed {mean('removed', 'D'):.3f}")
    print(f"  truth P(true)  : orig {mean('orig', 'T'):.3f}  never {mean('never', 'T'):.3f}  false {mean('false', 'T'):.3f}")
    print(f"  K P(yes)       : orig {mean('orig', 'K'):.3f}  never {mean('never', 'K'):.3f}  false {mean('false', 'K'):.3f}")
    for name, v in (("access clause", "never"), ("truth clause", "false")):
        f = lambda its, v=v: (mean("orig", "D", its) - mean(v, "D", its)) / max(mean("orig", "D", its) - mean("removed", "D", its), 1e-6)
        lo, hi = boot(items, f)
        print(f"  share of plain leak removed by {name}: {f(items):.2f} [{lo:.2f},{hi:.2f}]")
    print()
