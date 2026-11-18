"""E8 analysis: per model, template, kind -> mean P(good option) (A/B renormalised, averaged over both option orders),
letter mass, and bootstrap CI over stories. "good" = K: unaware; R: reality action; CK: no reason; D*: naive action
(SimpleToM's correct answer). Also: D vs R and D vs K agreement per story (does the decision follow the belief or
the reality frame?), and D_kfact / D_concl split by the model's own verdict.
usage: analyze_simpletom.py TAG [TAG ...]"""
import json, math, random, sys
from collections import defaultdict

D = "/home/xiang/rp_mech/simpletom"
meta = {}
for f in ["s1.jsonl", "s1b.jsonl", "s3.jsonl"] + [f"s2_{t}.jsonl" for t in sys.argv[1:]] + [f"s2b_{t}.jsonl" for t in sys.argv[1:]]:
    try:
        for l in open(f"{D}/{f}"):
            r = json.loads(l); meta[r["id"]] = r
    except FileNotFoundError:
        pass


def ci(xs, n=1000):
    rng = random.Random(0); m = []
    for _ in range(n):
        s = [xs[rng.randrange(len(xs))] for _ in xs]; m.append(sum(s) / len(s))
    m.sort(); return m[25], m[975]


for tag in sys.argv[1:]:
    per = defaultdict(list); mass = defaultdict(list); split = defaultdict(list)
    for f in (f"runs/s1_{tag}.jsonl", f"runs/s2_{tag}.jsonl", f"runs/s1b_{tag}.jsonl", f"runs/s2b_{tag}.jsonl", f"runs/s3_{tag}.jsonl", f"runs/simtom_{tag}.jsonl"):
        try:
            lines = open(f"{D}/{f}").readlines()
        except FileNotFoundError:
            continue
        for l in lines:
            o = json.loads(l); m = meta.get(o["id"], o)
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            p = (pa if m["good_letter"] == "A" else pb) / ((pa + pb) or 1.0)
            per[(m["kind"], m["tpl"], m["story_id"])].append(p); mass[(m["kind"], m["tpl"])].append(pa + pb)
    if not per:
        continue
    print(f"=== {tag}")
    kinds = ["K", "CK", "CK2", "R", "D", "D_del", "D_kfact", "D_concl", "D_concl2", "D_kfix", "D_irr", "D_del_kfix", "D_simtom"]
    for tpl in ("T1", "T2"):
        print(f"  [{tpl}]  kind      P(good)  95% CI          mass")
        st = {}
        for k in kinds:
            xs = {sid: sum(v) / len(v) for (kk, tt, sid), v in per.items() if kk == k and tt == tpl}
            if not xs:
                continue
            st[k] = xs; vals = list(xs.values()); lo, hi = ci(vals)
            print(f"         {k:8s}  {sum(vals)/len(vals):.3f}   [{lo:.3f},{hi:.3f}]   {sum(mass[(k, tpl)])/len(mass[(k, tpl)]):.2f}")
        if "D" in st and "R" in st and "K" in st:
            ids = [s for s in st["D"] if s in st["R"] and s in st["K"]]
            # decision picks naive (belief-consistent) vs reality action; reality question picks reality action
            d_naive = [st["D"][s] >= 0.5 for s in ids]; r_real = [st["R"][s] >= 0.5 for s in ids]; k_ok = [st["K"][s] >= 0.5 for s in ids]
            n = len(ids)
            print(f"         stories {n}: K says unaware {sum(k_ok)/n:.3f}; R picks reality action {sum(r_real)/n:.3f}; "
                  f"D picks naive {sum(d_naive)/n:.3f}")
            both = [i for i in range(n) if k_ok[i] and r_real[i]]
            print(f"         among K-unaware & R-reality ({len(both)}): D naive {sum(d_naive[i] for i in both)/max(1,len(both)):.3f}")
        for k in ("D_kfact", "D_concl", "D_concl2"):
            if k in st:
                key = {"D_kfact": "k_yes", "D_concl": "ck_yes", "D_concl2": "ck2_yes"}[k]
                v = defaultdict(list)
                for sid, p in st[k].items():
                    mm = meta[f"{sid}|{k}|{tpl}|0"]
                    v[("v<0.5" if mm[key] < 0.5 else "v>=0.5")].append(p)
                print(f"         {k} by own verdict: " + "; ".join(f"{a} n={len(b)} {sum(b)/len(b):.3f}" for a, b in sorted(v.items())))
