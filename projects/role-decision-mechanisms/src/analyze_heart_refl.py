"""Analyze E31 (build_heart_order.py). usage: analyze_heart_order.py TAG [TAG ...]
Accuracy (argmax over A-D, both rotations) and mean normalized P(correct) per condition; gain over nomem with bootstrap
CI over questions."""
import json
import math
import os
import random
import sys
from collections import defaultdict

D = os.path.expanduser(os.environ.get("D", "~/rp_mech/heart_order"))
meta = {}
for l in open(f"{D}/" + os.environ.get("PROMPTS", "order.jsonl").replace("TAG", sys.argv[1])):
    o = json.loads(l); meta[o["id"]] = (o["qid"], o["cond"], o["correct"])
C = tuple(os.environ.get("CONDS", "nomem,mem_pre,mem_post,profile_pre,profile_post").split(","))
for tag in sys.argv[1:]:
    acc = defaultdict(list); pc = defaultdict(list)
    for l in open(f"{D}/runs/" + os.environ.get("RUN", "order_TAG.jsonl").replace("TAG", tag)):
        o = json.loads(l); q, c, cor = meta[o["id"]]
        lp = {L: o[f"lp{L}"] for L in "ABCD"}; z = sum(math.exp(v) for v in lp.values())
        acc[(q, c)].append(float(max(lp, key=lp.get) == cor)); pc[(q, c)].append(math.exp(lp[cor]) / z)
    qs = sorted({k[0] for k in acc if all((k[0], c) in acc for c in C)})
    A = {k: sum(v) / len(v) for k, v in acc.items()}; PC = {k: sum(v) / len(v) for k, v in pc.items()}
    random.seed(0)
    print(f"## {tag}  (n={len(qs)} questions)")
    for c in C:
        a = sum(A[(q, c)] for q in qs) / len(qs); p = sum(PC[(q, c)] for q in qs) / len(qs)
        s = f"  {c:13s} acc {a:.3f}  P(correct) {p:.3f}"
        if c != "nomem":
            d = [A[(q, c)] - A[(q, "nomem")] for q in qs]
            bs = sorted(sum(d[random.randrange(len(d))] for _ in d) / len(d) for _ in range(2000))
            s += f"  gain {sum(d) / len(d):+.3f} [{bs[50]:+.3f},{bs[1949]:+.3f}]"
        print(s)
