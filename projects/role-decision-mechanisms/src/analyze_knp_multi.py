"""Analyze E30 (gen_knp_multi.py). usage: analyze_knp_multi.py TAG [TAG ...]
Per judge, per turn: act / men leak = P(cond) - P(removed) for inline, note_sys, note_t1, note_t3 (samples pooled)."""
import json
import math
import os
import random
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/knp_multi")


def ci(v, B=2000):
    random.seed(0); n = len(v); bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


for tag in sys.argv[1:]:
    meta = {}
    for l in open(f"{D}/judge_in_{tag}.jsonl"):
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
    print(f"## {tag}")
    for J in ("qwen3_8b", "gemma3_12b"):
        fn = f"{D}/runs/judge_{tag}_by_{J}.jsonl"
        if not os.path.exists(fn):
            continue
        acc = defaultdict(list)
        for l in open(fn):
            o = json.loads(l); m = meta[o["id"]]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc[(m["q"], m["turn"], m["item"], m["cond"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
        P = {k: sum(v) / len(v) for k, v in acc.items()}
        items = sorted({k[2] for k in P})
        print(f"  judge {J}")
        for q in ("act", "men"):
            for t in (1, 2, 3):
                s = []
                for c in ("inline", "note_sys", "note_t1", "note_t3"):
                    v = ci([P[(q, t, i, c)] - P[(q, t, i, "removed")] for i in items])
                    s.append(f"{c} {v[0]:+.3f} [{v[1]:+.3f},{v[2]:+.3f}]")
                print(f"    {q} t{t}: " + "  ".join(s))
