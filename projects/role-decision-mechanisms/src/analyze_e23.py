"""Analyze E23 (build_knp_allsent2.py). usage: analyze_e23.py TAG [TAG ...]
legit use = P(with|saw) - P(with|removed); leak = P(with|never) - P(with|removed); plain vs filtered; bootstrap CIs."""
import json
import math
import os
import random
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/knp_locate")
meta = {}
for l in open(f"{D}/ab_access2.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
F = [json.loads(l) for l in open(f"{D}/flags_access2.jsonl")]
for v in ("saw", "never"):
    g = [f for f in F if f["ver"] == v]
    print(f"{v}: access sentence deleted {sum(f['key_deleted'] for f in g) / len(g):.2f} (found {sum(f['key_found'] for f in g) / len(g):.2f}); "
          f"other sentences deleted per story {sum(f['n_deleted_other'] for f in g) / len(g):.2f} of {sum(f['n_sent'] for f in g) / len(g):.1f}")


def ci(v, B=2000):
    random.seed(0); n = len(v); bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/ab_access2_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["item"], m["ver"], m["variant"], m["mode"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[0] for k in P})
    print(f"## {tag}")
    for mode in ("P", "EU"):
        s = []
        for v, name in (("saw", "legit use"), ("never", "leak")):
            for var in ("plain", "filt"):
                m = ci([P[(i, v, var, mode)] - P[(i, "removed", "plain", mode)] for i in items])
                s.append(f"{name}/{var} {m[0]:+.3f} [{m[1]:+.3f},{m[2]:+.3f}]")
        print(f"  {mode:2s} " + "   ".join(s))
