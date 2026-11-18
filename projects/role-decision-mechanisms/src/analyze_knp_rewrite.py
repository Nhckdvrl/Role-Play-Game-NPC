"""Analyze E10b A/B part (gen_knp_rewrite.py) against plain E6 decisions. usage: analyze_knp_rewrite.py TAG [TAG ...]
Reports: rewrite drop rate of the unknowable sentence (content-word overlap < 0.5), A/B causal leak on rewritten
stories vs the plain E6 leak, and the rewritten leak split by whether the rewrite of the FULL story kept the sentence.
Free-form part: run analyze_knp_free.py ~/rp_mech/knp_rewrite TAG qwen3_8b gemma3_12b."""
import json
import math
import random
import sys
from collections import defaultdict

R = "/home/xiang/rp_mech/knp_rewrite"
K = "/home/xiang/rp_mech/knp"


def pw(run, meta):
    acc = defaultdict(list)
    for l in open(run):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["cond"], m["mode"])].append((pa if m["with_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    return {k: sum(v) / len(v) for k, v in acc.items()}


def ci(v, B=2000):
    random.seed(0); n = len(v)
    bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


for tag in sys.argv[1:]:
    rw = {(o["item"], o["cond"]): o for o in map(json.loads, open(f"{R}/rewrite_{tag}.jsonl"))}
    items = sorted({k[0] for k in rw})
    kept_full = {i: rw[(i, "full")]["kept"] for i in items}
    print(f"## {tag}: rewrite of the FULL story drops the unknowable sentence in {1 - sum(kept_full.values()) / len(items):.2f} of {len(items)} stories")
    ma = {}
    for l in open(f"{R}/ab_{tag}.jsonl"):
        o = json.loads(l); o.pop("messages"); ma[o["id"]] = o
    A = pw(f"{R}/runs/ab_{tag}.jsonl", ma)
    md = {}
    for l in open(f"{K}/dec.jsonl"):
        o = json.loads(l); o.pop("messages"); md[o["id"]] = o
    Dp = pw(f"{K}/runs/dec_{tag}.jsonl", md)
    for mode in ("P", "EU"):
        plain = ci([Dp[(i, "full", mode)] - Dp[(i, "removed", mode)] for i in items])
        rew = ci([A[(i, "full", mode)] - A[(i, "removed", mode)] for i in items])
        print(f"  {mode:2s} A/B leak  plain {plain[0]:+.3f} [{plain[1]:+.3f},{plain[2]:+.3f}]   rewritten {rew[0]:+.3f} [{rew[1]:+.3f},{rew[2]:+.3f}]")
        for kept in (True, False):
            g = [i for i in items if kept_full[i] == kept]
            if len(g) > 10:
                v = ci([A[(i, "full", mode)] - A[(i, "removed", mode)] for i in g])
                print(f"       rewrite {'kept' if kept else 'dropped'} the sentence (n={len(g)}): rewritten leak {v[0]:+.3f} [{v[1]:+.3f},{v[2]:+.3f}]")
    print()
