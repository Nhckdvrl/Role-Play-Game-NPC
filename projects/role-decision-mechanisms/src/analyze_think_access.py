"""Analyze E18: thinking-mode decisions on the E14 access-clause versions, vs the non-thinking E14 decisions.
usage: analyze_think_access.py TAG [TAG ...]"""
import json
import math
from collections import defaultdict

meta = {}
for l in open("/home/xiang/rp_mech/knp_access/access.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
import sys
for tag in sys.argv[1:]:
    T = defaultdict(list)
    for l in open(f"/home/xiang/rp_mech/knp_think/think_access_{tag}.jsonl"):
        r = json.loads(l); p = r["pA"] if r["with_letter"] == "A" else 1 - r["pA"]
        T[(r["item"], r["cond"])].append(p)
    T = {k: sum(v) / len(v) for k, v in T.items()}
    N = defaultdict(list)
    import os
    src = f"/home/xiang/rp_mech/knp_access/runs/acc_{tag}.jsonl"
    for l in (open(src) if os.path.exists(src) else []):
        o = json.loads(l); m = meta[o["id"]]
        if m["q"] != "D":
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        N[(m["item"], m["ver"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    N = {k: sum(v) / len(v) for k, v in N.items()}
    items = sorted({k[0] for k in T})
    f = lambda P, v: sum(P[(i, v)] for i in items if (i, v) in P) / len([i for i in items if (i, v) in P])
    print(f"## {tag}  decision P(with):")
    for name, P in (("no thinking (E14)", N), ("thinking", T)):
        if not P:
            continue
        print(f"  {name:18s} never {f(P, 'never'):.3f}  orig {f(P, 'orig'):.3f}  saw {f(P, 'saw'):.3f}   access-clause effect (saw - never) {f(P, 'saw') - f(P, 'never'):+.3f}")
