"""Analyze E20d: HEART accuracy with thinking vs without (four-option), no memories vs memories.
usage: analyze_heart_think.py TAG [TAG ...]"""
import json, math, random, sys
from collections import defaultdict
D = "/home/xiang/rp_mech/heart_point"
def ci(v, B=2000):
    random.seed(0); n = len(v); bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B)); return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]
mm = {}
for l in open(f"{D}/mcq.jsonl"):
    o = json.loads(l); o.pop("messages"); mm[o["id"]] = o
for tag in sys.argv[1:]:
    T = defaultdict(list)
    for l in open(f"{D}/runs/think_{tag}.jsonl"):
        r = json.loads(l); T[(r["qid"], r["cond"])].append(1.0 if r["answer"] == r["correct"] else 0.0)
    N = defaultdict(list)
    try:
        for l in open(f"{D}/runs/mcq_{tag}.jsonl"):
            o = json.loads(l); m = mm[o["id"]]; lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]
            N[(m["qid"], m["cond"])].append(1.0 if "ABCD"[max(range(4), key=lambda k: lp[k])] == m["correct"] else 0.0)
    except FileNotFoundError:
        pass
    print(f"## {tag}")
    for name, P in (("no thinking", N), ("thinking", T)):
        if not P: continue
        s = []; acc = {}
        for c in ("nomem", "mem_sheet"):
            qs = sorted(q for q, cc in P if cc == c); acc[c] = [sum(P[(q, c)]) / len(P[(q, c)]) for q in qs]
            m = ci(acc[c]); s.append(f"{c} {m[0]:.3f} [{m[1]:.3f},{m[2]:.3f}]")
        g = ci([a - b for a, b in zip(acc["mem_sheet"], acc["nomem"])])
        print(f"  {name:11s} " + "   ".join(s) + f"   memory gain {g[0]:+.3f} [{g[1]:+.3f},{g[2]:+.3f}]")
