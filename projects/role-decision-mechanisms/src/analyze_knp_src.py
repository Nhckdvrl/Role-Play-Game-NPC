"""Analyze E37. usage: analyze_knp_src.py TAG [...]"""
import json
import math
import os
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/knp_src")
meta = {}
for l in open(f"{D}/src.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/src_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["ver"], m["q"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[0] for k in P})
    mean = lambda v, q: sum(P[(i, v, q)] for i in items) / len(items)
    use = lambda v, q: mean(v, q) - mean("removed", q)
    print(f"## {tag}  orig use P {use('orig', 'DP'):+.3f} EU {use('orig', 'DEU'):+.3f}")
    for q in ("DP", "DEU"):
        s = []
        for pos in ("b", "a"):
            sw, tl, nv = use(f"saw_{pos}", q), use(f"told_{pos}", q), use(f"never_{pos}", q)
            s.append(f"{pos}: saw {sw:+.3f} told {tl:+.3f} never {nv:+.3f}  discr(saw-never) {sw - nv:+.3f} (told-never) {tl - nv:+.3f}")
        print(f"  {q:3s} " + "   |   ".join(s))
    print("  K   " + "  ".join(f"{v} {mean(v, 'K'):.2f}" for v in ("orig", "saw_b", "saw_a", "told_b", "told_a", "never_b", "never_a")))
