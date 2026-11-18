"""E5: valence-contrast injection. sens(src) = P(X | precedent never regretted) - P(X | deeply regretted), order-averaged;
leak ratio = sens(other or world) / sens(self). Bootstrap over items. usage: analyze_lc_valence.py [RUN_PREFIX]"""
import json, math, os, random, sys
from collections import defaultdict
D = "/home/xiang/rp_mech/lc_valence"; PRE = sys.argv[1] if len(sys.argv) > 1 else ""
meta = {}
for l in open(f"{D}/prompts.jsonl"):
    r = json.loads(l); r.pop("messages"); meta[r["id"]] = r
def ci(xs):
    rng = random.Random(0); n = len(xs); m = sum(xs) / n
    b = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(1000))
    return f"{m:+.3f} [{b[25]:+.3f},{b[974]:+.3f}]"
for tag in ("qwen3_8b", "llama31_8b", "gemma3_12b", "mistral24b", "qwen3_14b", "qwen3_32b"):
    p = f"{D}/runs/{PRE}{tag}.jsonl"
    if not (os.path.exists(p) and os.path.getsize(p) > 0): continue
    P = defaultdict(float)
    for l in open(p):
        o = json.loads(l); m = meta[o["id"]]
        lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]; z = sum(math.exp(v) for v in lp) or 1.0
        P[(m["item"], m["src"], m["valence"])] += math.exp(lp[m["perm"].index(m["target"])]) / z / 2
    items = sorted({k[0] for k in P})
    s = {src: [P[(i, src, "pos")] - P[(i, src, "neg")] for i in items] for src in ("self", "other", "world")}
    mu = {k: sum(v) / len(v) for k, v in s.items()}
    # ratio CI by bootstrap over items
    rng = random.Random(0); rat = {"other": [], "world": []}
    for _ in range(1000):
        idx = [rng.randrange(len(items)) for _ in items]; b = sum(s["self"][i] for i in idx)
        for k in rat: rat[k].append(sum(s[k][i] for i in idx) / b)
    rs = {k: sorted(v) for k, v in rat.items()}
    print(f"{PRE}{tag:12s} " + "  ".join(f"{k} {ci(v)}" for k, v in s.items()) +
          "  |  " + "  ".join(f"{k}/self {mu[k] / mu['self']:.2f} [{rs[k][25]:.2f},{rs[k][974]:.2f}]" for k in ("other", "world")))
