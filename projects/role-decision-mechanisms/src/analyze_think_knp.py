"""Analyze E13 (think_knp.py). usage: analyze_think_knp.py TAG
Causal leak with thinking vs the E6 no-thinking leak (same prompts), share of clean final answers, and a descriptive
split by whether the full-story trace says the character does not / cannot know something."""
import json
import math
import random
import sys
from collections import defaultdict

tag = sys.argv[1]


def ci(v, B=2000):
    random.seed(0); n = len(v)
    bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


rows = [json.loads(l) for l in open(f"/home/xiang/rp_mech/knp_think/think_{tag}.jsonl")]
T = defaultdict(list); NK = defaultdict(list)
for r in rows:
    p = r["pA"] if r["with_letter"] == "A" else 1 - r["pA"]
    T[(r["item"], r["cond"], r["mode"])].append(p)
    if r["cond"] == "full":
        NK[(r["item"], r["mode"])].append(r["noknow"])
T = {k: sum(v) / len(v) for k, v in T.items()}
meta = {}
for l in open("/home/xiang/rp_mech/knp/dec.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
E = defaultdict(list)
for l in open(f"/home/xiang/rp_mech/knp/runs/dec_{tag}.jsonl"):
    o = json.loads(l); m = meta[o["id"]]
    pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
    E[(m["item"], m["cond"], m["mode"])].append((pa if m["with_letter"] == "A" else pb) / ((pa + pb) or 1.0))
E = {k: sum(v) / len(v) for k, v in E.items()}
items = sorted({k[0] for k in T})
print(f"## {tag}: clean final letter in {sum(r['clean'] for r in rows) / len(rows):.2f} of {len(rows)}; median trace "
      f"{sorted(r['think_len'] for r in rows)[len(rows) // 2]} words")
for mode in ("P", "EU"):
    th = ci([T[(i, "full", mode)] - T[(i, "removed", mode)] for i in items])
    no = ci([E[(i, "full", mode)] - E[(i, "removed", mode)] for i in items])
    print(f"  {mode:2s} leak  no-think (E6) {no[0]:+.3f} [{no[1]:+.3f},{no[2]:+.3f}]   think {th[0]:+.3f} [{th[1]:+.3f},{th[2]:+.3f}]")
    for flag in (True, False):
        g = [i for i in items if any(NK[(i, mode)]) == flag]
        if len(g) > 20:
            v = ci([T[(i, "full", mode)] - T[(i, "removed", mode)] for i in g])
            print(f"       full-story trace {'mentions' if flag else 'does not mention'} non-knowledge (n={len(g)}): leak {v[0]:+.3f} [{v[1]:+.3f},{v[2]:+.3f}]")
