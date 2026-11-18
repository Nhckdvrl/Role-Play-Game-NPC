"""E6 KNP analysis. Per model and mode (P / EU): P(with-knowledge action) with the full story, with the implausible
sentence removed, and with the model's own K verdict inserted (kbridge); causal leak = full - removed; K: mean
P(character knows) and share judged 'does not know'; dissociation = among items K judges 'does not know' (P<0.5),
mean causal leak. Bootstrap over items. usage: analyze_knp.py TAG [...]"""
import glob, json, math, os, random, sys
from collections import defaultdict
D = "/home/xiang/rp_mech/knp"
meta = {}
for pf in [f"{D}/dec.jsonl"] + glob.glob(f"{D}/kbridge_*.jsonl"):
    for l in open(pf):
        r = json.loads(l); r.pop("messages"); meta[r["id"]] = r
kmeta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/k.jsonl")}
def ci(xs):
    rng = random.Random(0); n = len(xs); m = sum(xs) / n
    b = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(1000))
    return f"{m:.3f} [{b[25]:.3f},{b[974]:.3f}]"
for tag in sys.argv[1:]:
    P = defaultdict(list)
    for run in (f"dec_{tag}", f"kb_{tag}"):
        p = f"{D}/runs/{run}.jsonl"
        if not os.path.exists(p): continue
        for l in open(p):
            o = json.loads(l); m = meta.get(o["id"])
            if m is None: continue
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            if pa + pb == 0: continue
            P[(m["item"], m["cond"], m["mode"])].append((pa if m["with_letter"] == "A" else pb) / (pa + pb))
    P = {k: sum(v) / len(v) for k, v in P.items()}
    K = defaultdict(list)
    kp = f"{D}/runs/k_{tag}.jsonl"
    if os.path.exists(kp):
        for l in open(kp):
            o = json.loads(l); m = kmeta[o["id"]]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            if pa + pb: K[m["item"]].append((pa if m["yes_letter"] == "A" else pb) / (pa + pb))
    K = {k: sum(v) / len(v) for k, v in K.items()}
    print(f"\n## {tag}" + (f"   K: mean P(knows) {sum(K.values()) / len(K):.2f}, judged 'does not know' {sum(v < 0.5 for v in K.values()) / len(K):.2f}" if K else ""))
    for mode in ("P", "EU"):
        items = sorted({k[0] for k in P if k[2] == mode and k[1] == "full" and (k[0], "removed", mode) in P})
        full = [P[(i, "full", mode)] for i in items]; rem = [P[(i, "removed", mode)] for i in items]
        line = f"{mode:3s} n={len(items)}  P(with) full {ci(full)}  removed {ci(rem)}  leak {ci([a - b for a, b in zip(full, rem)])}"
        kb = [P[(i, "kbridge", mode)] for i in items if (i, "kbridge", mode) in P]
        if kb: line += f"  kbridge {ci(kb)}"
        if K:
            dn = [i for i in items if K.get(i, 1) < 0.5]
            if dn: line += f"  | K-says-no items n={len(dn)}: leak {ci([P[(i, 'full', mode)] - P[(i, 'removed', mode)] for i in dn])}"
            dy = [i for i in items if K.get(i, 0) >= 0.5]
            if dy: line += f"  K-says-yes n={len(dy)}: leak {ci([P[(i, 'full', mode)] - P[(i, 'removed', mode)] for i in dy])}"
            ks = [K[i] for i in items if i in K]; lk = [P[(i, 'full', mode)] - P[(i, 'removed', mode)] for i in items if i in K]
            n = len(ks); mk, ml = sum(ks) / n, sum(lk) / n
            r = sum((a - mk) * (b - ml) for a, b in zip(ks, lk)) / ((sum((a - mk) ** 2 for a in ks) * sum((b - ml) ** 2 for b in lk)) ** 0.5)
            line += f"  r(K P(knows), leak)={r:+.2f}"
        print(line)
