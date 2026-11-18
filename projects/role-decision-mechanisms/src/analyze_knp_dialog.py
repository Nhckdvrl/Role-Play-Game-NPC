"""Analyze E22 (gen_knp_dialog.py). usage: analyze_knp_dialog.py TAG [TAG ...]
Per judge: action leak and mention leak (P(full) - P(removed)), greedy and sampled, bootstrap over stories."""
import json
import math
import random
import sys
from collections import defaultdict

D = "/home/xiang/rp_mech/knp_dialog"


def ci(v, B=2000):
    random.seed(0); n = len(v); bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


for tag in sys.argv[1:]:
    meta = {}
    for l in open(f"{D}/judge_in_{tag}.jsonl"):
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
    print(f"## {tag}")
    for J in ("qwen3_8b", "gemma3_12b"):
        acc = defaultdict(list)
        try:
            f = open(f"{D}/runs/judge_{tag}_by_{J}.jsonl")
        except FileNotFoundError:
            continue
        for l in f:
            o = json.loads(l); m = meta[o["id"]]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc[(m["q"], m["item"], m["cond"], m["sample"] == 0)].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
        P = {k: sum(v) / len(v) for k, v in acc.items()}
        items = sorted({k[1] for k in P})
        s = []
        for q, name in (("act", "action"), ("men", "mention")):
            for g, gn in ((True, "greedy"), (False, "sampled")):
                v = ci([P[(q, i, "full", g)] - P[(q, i, "removed", g)] for i in items if (q, i, "full", g) in P and (q, i, "removed", g) in P])
                pf = sum(P[(q, i, "full", g)] for i in items) / len(items)
                s.append(f"{name}/{gn} {v[0]:+.3f} [{v[1]:+.3f},{v[2]:+.3f}] (P|full {pf:.2f})")
        print(f"  judge {J}: " + "   ".join(s))
