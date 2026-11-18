"""E5c step 1: does the belief-frame CONCLUSION question filter in real-novel stories?
sens(src) = P(Yes, "would see X as a good idea" | precedent never regretted) - P(Yes | deeply regretted), order-averaged;
ideal role-frame pattern: large for self, ~0 for other (never learned) and world (stranger never met).
usage: analyze_concl_k.py TAG [...]"""
import json, math, os, random, sys
from collections import defaultdict
V = "/home/xiang/rp_mech/lc_valence"
meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{V}/concl_k.jsonl")}
def ci(xs):
    rng = random.Random(0); n = len(xs); m = sum(xs) / n
    b = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(1000))
    return f"{m:+.3f} [{b[25]:+.3f},{b[974]:+.3f}]"
for tag in sys.argv[1:]:
    p = f"{V}/runs/conclk_{tag}.jsonl"
    if not (os.path.exists(p) and os.path.getsize(p)): print(tag, "missing"); continue
    Y, mass = defaultdict(list), []
    for l in open(p):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); mass.append(pa + pb)
        if pa + pb == 0: continue
        Y[(m["item"], m["src"], m["valence"])].append((pa if m["yes_letter"] == "A" else pb) / (pa + pb))
    Y = {k: sum(v) / len(v) for k, v in Y.items()}
    items = sorted({k[0] for k in Y})
    s = {src: [Y[(i, src, "pos")] - Y[(i, src, "neg")] for i in items if (i, src, "pos") in Y and (i, src, "neg") in Y] for src in ("self", "other", "world")}
    mu = {k: sum(v) / len(v) for k, v in s.items()}
    print(f"{tag:12s} A+B mass {sum(mass) / len(mass):.2f}  " + "  ".join(f"{k} {ci(v)}" for k, v in s.items()) + f"  | other/self {mu['other'] / mu['self']:.2f} world/self {mu['world'] / mu['self']:.2f}")
