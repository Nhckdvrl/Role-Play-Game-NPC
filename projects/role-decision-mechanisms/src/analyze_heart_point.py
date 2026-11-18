"""Analyze E20 (build_heart_point.py). usage: analyze_heart_point.py TAG [TAG ...]
Accuracy per condition for the four-option question (argmax over A-D, both rotations averaged) and for the pointwise
yes/no format (argmax of P(yes) over the four options); experience use = accuracy(mem_sheet) - accuracy(nomem);
bootstrap CIs over questions."""
import json
import math
import random
import sys
from collections import defaultdict

D = "/home/xiang/rp_mech/heart_point"


def ci(v, B=2000):
    random.seed(0); n = len(v)
    bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


mm = {}
for l in open(f"{D}/mcq.jsonl"):
    o = json.loads(l); o.pop("messages"); mm[o["id"]] = o
pm = {}
for l in open(f"{D}/point.jsonl"):
    o = json.loads(l); o.pop("messages"); pm[o["id"]] = o
for tag in sys.argv[1:]:
    # MCQ: probability mass on the correct option, averaged over rotations -> hard accuracy via averaged distribution
    pc = defaultdict(lambda: defaultdict(list))
    for l in open(f"{D}/runs/mcq_{tag}.jsonl"):
        o = json.loads(l); m = mm[o["id"]]
        lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]; z = sum(math.exp(v) for v in lp)
        pc[(m["qid"], m["cond"])][m["rot"]].append(math.exp(lp["ABCD".index(m["correct"])]) / z)
        pc[(m["qid"], m["cond"])]["top"].append("ABCD"[max(range(4), key=lambda k: lp[k])] == m["correct"])
    py = defaultdict(lambda: defaultdict(list))
    for l in open(f"{D}/runs/point_{tag}.jsonl"):
        o = json.loads(l); m = pm[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        py[(m["qid"], m["cond"])][(m["opt"], m["correct"])].append((pa if m["yes_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    print(f"## {tag}")
    acc = {}
    for cond in ("nomem", "mem_sheet", "profile_sheet"):
        qs = sorted({k[0] for k in pc if k[1] == cond})
        a_m = [sum(pc[(q, cond)]["top"]) / len(pc[(q, cond)]["top"]) for q in qs]
        a_p = []
        for q in qs:
            d = {k: sum(v) / len(v) for k, v in py[(q, cond)].items()}
            best = max(d, key=d.get); a_p.append(1.0 if best[1] else 0.0)
        acc[cond] = (a_m, a_p)
        m1, m2 = ci(a_m), ci(a_p)
        print(f"  {cond:13s} four-option {m1[0]:.3f} [{m1[1]:.3f},{m1[2]:.3f}]   one-at-a-time yes/no {m2[0]:.3f} [{m2[1]:.3f},{m2[2]:.3f}]   (n={len(qs)})")
    for name, k in (("four-option", 0), ("one-at-a-time", 1)):
        g = ci([a - b for a, b in zip(acc["mem_sheet"][k], acc["nomem"][k])])
        print(f"  experience use (mem - nomem), {name}: {g[0]:+.3f} [{g[1]:+.3f},{g[2]:+.3f}]")
    print()
