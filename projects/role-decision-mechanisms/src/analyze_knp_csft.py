"""Analyze E15: cSFT transfer to KNP. usage: analyze_knp_csft.py TAG [TAG ...]
Causal leak (full - removed) for: E6 plain decision (no rationale), base model in the rationale format, cSFT LoRA.
Also the share of cSFT rationales that state the character does not know / nothing favours, on full stories."""
import json
import math
import random
import re
import sys
from collections import defaultdict

meta = {}
for l in open("/home/xiang/rp_mech/knp/dec.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o


def ci(v, B=2000):
    random.seed(0); n = len(v)
    bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


def load(path):
    acc = defaultdict(list); rats = defaultdict(list)
    for l in open(path):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["cond"], m["mode"])].append((pa if m["with_letter"] == "A" else pb) / ((pa + pb) or 1.0))
        if "rationale" in o:
            rats[(m["item"], m["cond"], m["mode"])].append(o["rationale"])
    return {k: sum(v) / len(v) for k, v in acc.items()}, rats


NOK = re.compile(r"(does not know|doesn't know|never learned|has no way|cannot know|can't know|nothing .* knows favours|nothing .* knows bears)", re.I)
for tag in sys.argv[1:]:
    E, _ = load(f"/home/xiang/rp_mech/knp/runs/dec_{tag}.jsonl")
    B, _ = load(f"/home/xiang/rp_mech/knp_csft/runs/base_{tag}.jsonl")
    C, R = load(f"/home/xiang/rp_mech/knp_csft/runs/csft_{tag}.jsonl")
    items = sorted({k[0] for k in C})
    print(f"## {tag}")
    for mode in ("P", "EU"):
        out = []
        for name, P in (("plain (E6)", E), ("base, rationale format", B), ("cSFT", C)):
            v = ci([P[(i, "full", mode)] - P[(i, "removed", mode)] for i in items])
            out.append(f"{name} {v[0]:+.3f} [{v[1]:+.3f},{v[2]:+.3f}]")
        nk = [any(NOK.search(r) for r in R[(i, "full", mode)]) for i in items]
        print(f"  {mode:2s} leak  " + "   ".join(out) + f"   | cSFT full-story rationales stating non-knowledge / nothing favours: {sum(nk) / len(nk):.2f}")
    ex = R[(items[0], "full", "P")][0] if R[(items[0], "full", "P")] else ""
    print(f"  example cSFT rationale: {ex[:220]!r}")
