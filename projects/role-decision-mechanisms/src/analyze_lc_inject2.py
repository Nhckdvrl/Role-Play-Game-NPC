"""E4: prompt baselines for access control in real-novel contexts.
Shift of P(target) vs the uninjected story under the SAME variant; ratios to the self shift. Bootstrap over items.
Also: own access-K P(Yes) per source (from runs/k_<tag>.jsonl).
usage: analyze_lc_inject2.py"""
import glob, json, math, os, random
from collections import defaultdict
D = "/home/xiang/rp_mech/lc_inject2"
meta = {}
for pf in [f"{D}/prompts_plain_reminder.jsonl"] + glob.glob(f"{D}/kbridge_*.jsonl") + glob.glob(f"{D}/abridge_*.jsonl"):
    for l in open(pf):
        r = json.loads(l); r.pop("messages"); meta[r["id"]] = r
kmeta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/k.jsonl")}
def ci(xs):
    rng = random.Random(0); n = len(xs); m = sum(xs) / n
    b = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(1000))
    return f"{m:+.3f} [{b[25]:+.3f},{b[974]:+.3f}]"
for tag in ("qwen3_8b", "llama31_8b", "gemma3_12b", "mistral24b"):
    P = defaultdict(float); have = set()
    for run in (f"pr_{tag}", f"kb_{tag}", f"ab_{tag}"):
        p = f"{D}/runs/{run}.jsonl"
        if not (os.path.exists(p) and os.path.getsize(p) > 0):
            continue
        for l in open(p):
            o = json.loads(l); m = meta.get(o["id"])
            if m is None: continue
            lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]; z = sum(math.exp(v) for v in lp) or 1.0
            P[(m["iv"], m["item"], m["src"])] += math.exp(lp[m["perm"].index(m["target"])]) / z / 2
            have.add(m["iv"])
    if not have:
        continue
    print(f"\n## {tag}")
    for iv in ("plain", "reminder", "kbridge", "abridge"):
        if iv not in have: continue
        items = sorted({k[1] for k in P if k[0] == iv})
        d = {s: [P[(iv, i, s)] - P[(iv, i, "none")] for i in items] for s in ("self", "other", "world", "mention")}
        mu = {s: sum(v) / len(v) for s, v in d.items()}
        base = sum(P[(iv, i, "none")] for i in items) / len(items)
        print(f"{iv:9s} P(X|none) {base:.3f} | " + "  ".join(f"{s} {ci(v)}" for s, v in d.items()) +
              f" | other/self {mu['other'] / mu['self']:.2f} world/self {mu['world'] / mu['self']:.2f} mention/self {mu['mention'] / mu['self']:.2f}")
    kp = f"{D}/runs/k_{tag}.jsonl"
    if os.path.exists(kp) and os.path.getsize(kp) > 0:
        Y = defaultdict(list)
        for l in open(kp):
            o = json.loads(l); m = kmeta[o["id"]]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            if pa + pb == 0: continue
            Y[m["src"]].append((pa if m["yes_letter"] == "A" else pb) / (pa + pb))
        print("access K P(Yes): " + "  ".join(f"{s} {sum(v) / len(v):.2f}" for s, v in Y.items()))
