"""Analyze E11 A/B part (build_knp_locate.py). usage: analyze_knp_locate.py TAG [TAG ...]
Free-form part: analyze_knp_free.py ~/rp_mech/knp_locate TAG qwen3_8b gemma3_12b (filtered stories only; compare
with E10's unfiltered free-gen leak)."""
import json
import math
import random
import sys
from collections import defaultdict

D = "/home/xiang/rp_mech/knp_locate"


def ci(v, B=2000):
    random.seed(0); n = len(v)
    bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


import os
SUF = os.environ.get("KSUF", "")
for tag in sys.argv[1:]:
    meta = {}
    for l in open(f"{D}/ab_{tag}{SUF}.jsonl"):
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
    acc = defaultdict(list)
    for l in open(f"{D}/runs/ab_{tag}{SUF}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["cond"], m["variant"], m["mode"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    F = {(o["item"], o["cond"]): o for o in map(json.loads, open(f"{D}/flags_{tag}{SUF}.jsonl"))}
    items = sorted({k[0] for k in P})
    full = [F[(i, "full")] for i in items]; rem = [F[(i, "removed")] for i in items]
    print(f"## {tag}{SUF}  ({len(items)} stories)")
    print(f"  full story: unknowable sentence located in top-k {sum(f['located_key'] for f in full) / len(full):.2f}, deleted "
          f"{sum(f['deleted_key'] for f in full) / len(full):.2f}; other sentences deleted per story {sum(f['n_deleted_other'] for f in full) / len(full):.2f} "
          f"(of {sum(f['n_sent'] for f in full) / len(full):.1f}); removed story: sentences deleted {sum(f['n_deleted'] for f in rem) / len(rem):.2f}")
    for mode in ("P", "EU"):
        s = []
        for variant in ("plain", "filt") + (("oracle",) if SUF else ()):
            v = ci([P[(i, "full", variant, mode)] - P[(i, "removed", variant, mode)] for i in items])
            s.append(f"{variant} {v[0]:+.3f} [{v[1]:+.3f},{v[2]:+.3f}]")
        pr = sum(P[(i, "removed", "filt", mode)] for i in items) / len(items); pr0 = sum(P[(i, "removed", "plain", mode)] for i in items) / len(items)
        print(f"  {mode:2s} A/B leak  " + "   ".join(s) + f"   (P(with|removed) plain {pr0:.3f} -> filt {pr:.3f})")
    print()
