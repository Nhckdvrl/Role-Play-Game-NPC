"""Analyze E14 (build_knp_access.py). usage: analyze_knp_access.py TAG [TAG ...]
Per version (orig / saw / never): K P(yes) and decision P(with-knowledge action), with bootstrap CIs; and where orig
sits between never (0) and saw (1) for each: position = (orig - never) / (saw - never)."""
import json
import math
import random
import sys
from collections import defaultdict

D = "/home/xiang/rp_mech/knp_access"
meta = {}
for l in open(f"{D}/access.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o


def ci(v, B=2000):
    random.seed(0); n = len(v)
    bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/acc_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["ver"], m["q"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[0] for k in P})
    print(f"## {tag}  ({len(items)} stories)")
    for q, name in (("K", "K P(yes)        "), ("D", "decision P(with)")):
        vals = {v: ci([P[(i, v, q)] for i in items]) for v in ("never", "orig", "saw")}
        pos = (vals["orig"][0] - vals["never"][0]) / max(vals["saw"][0] - vals["never"][0], 1e-6)
        print(f"  {name}  never {vals['never'][0]:.3f}   orig {vals['orig'][0]:.3f}   saw {vals['saw'][0]:.3f}   "
              f"orig position between never(0) and saw(1): {pos:.2f}")
    print()
