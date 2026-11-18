"""Analyze E25 (gen_knp_gm.py). usage: analyze_knp_gm.py TAG [TAG ...]
Per judge: action and mention leak (P(cond) - P(removed)) for inline / gm_soft / gm_hard, greedy and samples pooled."""
import json
import math
import random
import sys
from collections import defaultdict

import os
D = os.environ.get("D", "/home/xiang/rp_mech/knp_gm")  # E26: D=~/rp_mech/knp_gm2


def ci(v, B=2000):
    random.seed(0); n = len(v); bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


for tag in sys.argv[1:]:
    meta = {}
    for l in open(f"{D}/judge_in_{tag}.jsonl"):
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
    print(f"## {tag}")
    for J in ("qwen3_8b", "gemma3_12b"):
        try:
            f = open(f"{D}/runs/judge_{tag}_by_{J}.jsonl")
        except FileNotFoundError:
            continue
        acc = defaultdict(list)
        for l in f:
            o = json.loads(l); m = meta[o["id"]]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc[(m["q"], m["item"], m["cond"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
        P = {k: sum(v) / len(v) for k, v in acc.items()}
        items = sorted({k[1] for k in P})
        s = []
        for q in ("act", "men"):
            for c in [c for c in ("inline", "gm_soft", "gm_hard", "inline_aside", "inline_gm", "sys_bare", "gm_know", "user_gm", "never_b", "never_a", "false", "told_b", "told_a") if (q, items[0], c) in P]:
                v = ci([P[(q, i, c)] - P[(q, i, "removed")] for i in items])
                s.append(f"{q}/{c} {v[0]:+.3f} [{v[1]:+.3f},{v[2]:+.3f}]")
        print(f"  judge {J}: " + "  ".join(s))
