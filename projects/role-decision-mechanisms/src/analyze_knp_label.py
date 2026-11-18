"""Analyze E27 (build_knp_label.py). usage: analyze_knp_label.py TAG [TAG ...]
Per version: decision leak P(with|ver) - P(with|removed) for P and EU modes (with % of orig leak removed), and K = P(knows)."""
import json
import math
import os
import random
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/knp_label")
meta = {}
for l in open(f"{D}/label.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o


def ci(v, B=2000):
    random.seed(0); n = len(v); bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


V = ("orig", "never_b", "never_a", "aside", "gm_know", "gm_inline", "false")
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/label_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["ver"], m["q"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[0] for k in P})
    print(f"## {tag}")
    for q in ("DP", "DEU"):
        base = ci([P[(i, "orig", q)] - P[(i, "removed", q)] for i in items])[0]
        s = []
        for v in V:
            m = ci([P[(i, v, q)] - P[(i, "removed", q)] for i in items])
            s.append(f"{v} {m[0]:+.3f} [{m[1]:+.3f},{m[2]:+.3f}] ({100 * (1 - m[0] / base):.0f}%)" if v != "orig" else f"orig {m[0]:+.3f}")
        print(f"  {q:3s} leak: " + "  ".join(s))
    print("  K:   " + "  ".join(f"{v} {sum(P[(i, v, 'K')] for i in items) / len(items):.2f}" for v in V))
