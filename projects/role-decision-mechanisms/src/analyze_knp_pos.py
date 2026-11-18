"""Analyze E27c (build_knp_pos.py). usage: analyze_knp_pos.py TAG [TAG ...]
Table: % of orig decision leak removed (P / EU) and K, per type x paraphrase x position."""
import json
import math
import os
import sys
from collections import defaultdict

D = os.path.expanduser(os.environ.get("D", "~/rp_mech/knp_pos"))
F = os.environ.get("F", "pos")  # E27d: F=pos_nat
meta = {}
for l in open(f"{D}/{F}.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/{F}_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["ver"], m["q"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[0] for k in P})
    mean = lambda v, q: sum(P[(i, v, q)] for i in items) / len(items)
    leak = lambda v, q: mean(v, q) - mean("removed", q)
    EU = (items[0], "orig", "DEU") in P
    print(f"## {tag}  orig leak P {leak('orig', 'DP'):+.3f}" + (f" EU {leak('orig', 'DEU'):+.3f}" if EU else "") + f"  K(orig) {mean('orig', 'K'):.2f}")
    PS = os.environ.get("PS", "p1,p2").split(",")
    POS = os.environ.get("POS", "b,a").split(",")
    for t in ("acc", "lab", "tru"):
        for p in PS:
            s = []
            for pos in POS:
                v = f"{t}_{p}_{pos}"
                s.append(f"{pos}: P {100 * (1 - leak(v, 'DP') / leak('orig', 'DP')):4.0f}%" + (f"  EU {100 * (1 - leak(v, 'DEU') / leak('orig', 'DEU')):4.0f}%" if EU else "") + f"  K {mean(v, 'K'):.2f}")
            print(f"  {t} {p}   " + "   |   ".join(s))
