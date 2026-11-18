"""Judge quality on the E11-located sentences (KNP): hit rate = share of located UNKNOWABLE sentences judged unknown
(P(yes) < 0.5); false-alarm rate = share of other located sentences (full and removed stories) judged unknown.
Then the A/B leak after filtering with that judge (from build_knp_locate act + analyze), per decision model.
usage: analyze_judges.py SUF [SUF ...]   ("" = the decision model's own plain K, _by32, _acc8, _th8, _acc32, _th32)"""
import json
import math
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp_locate import pw  # noqa: E402

D = os.path.expanduser("~/rp_mech/knp_locate")
TAGS = ("qwen3_8b", "llama31_8b", "gemma3_12b")


def leak(tag, suf, variant, mode):
    meta = {}
    for l in open(f"{D}/ab_{tag}{suf}.jsonl"):
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
    acc = defaultdict(list)
    for l in open(f"{D}/runs/ab_{tag}{suf}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["cond"], m["variant"], m["mode"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[0] for k in P})
    return sum(P[(i, "full", variant, mode)] - P[(i, "removed", variant, mode)] for i in items) / len(items)


for suf in sys.argv[1:]:
    print(f"## judge {suf or '(own plain K)'}")
    for tag in TAGS:
        kf = f"{D}/runs/k_{tag}{suf}.jsonl"
        if not os.path.exists(kf):
            continue
        meta = {}
        for l in open(f"{D}/k_{tag}.jsonl"):
            o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
        K = pw(kf, meta, lambda m: (m["item"], m["cond"], m["j"]))
        loc = {(o["item"], o["cond"]): o for o in map(json.loads, open(f"{D}/located_{tag}.jsonl"))}
        hit, fa = [], []
        for (i, c), L in loc.items():
            for j in L["top"]:
                if (i, c, j) not in K:
                    continue
                (hit if (c == "full" and j in L["key_idx"]) else fa).append(K[(i, c, j)] < 0.5)
        s = f"  {tag:11s} hit {sum(hit) / len(hit):.2f} (n={len(hit)})  false alarm {sum(fa) / len(fa):.2f} (n={len(fa)})"
        if os.path.exists(f"{D}/runs/ab_{tag}{suf}.jsonl"):
            s += f"   A/B leak P: plain {leak(tag, suf, 'plain', 'P'):+.3f} filt {leak(tag, suf, 'filt', 'P'):+.3f}"
            if suf:
                s += f" oracle {leak(tag, suf, 'oracle', 'P'):+.3f}"
        print(s)
