"""Analyze step-5 on E27c prompts (api_knp_access.py with PROMPTS=pos_api.jsonl).  P-mode decision only.
usage: analyze_api_pos.py [FILE]"""
import json
import os
import sys
from collections import defaultdict

f = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/rp_mech/api/step5_pos.jsonl")
acc = defaultdict(list); err = 0
for l in open(f):
    o = json.loads(l)
    if o["answer"] is None:
        err += 1; continue
    acc[(o["item"], o["ver"], o["q"])].append(float(o["answer"] == o["pos_letter"]))
P = {k: sum(v) / len(v) for k, v in acc.items()}
items = sorted({k[0] for k in P if all((k[0], v, "DP") in P for v in ("orig", "removed"))})
def mean(v, q):
    xs = [P[(i, v, q)] for i in items if (i, v, q) in P]
    return sum(xs) / len(xs) if xs else float("nan")
base = mean("orig", "DP") - mean("removed", "DP")
print(f"n items {len(items)}  parse errors {err}  orig leak {base:+.3f}  K(orig) {mean('orig', 'K'):.2f}")
for t in ("acc", "lab", "tru"):
    for p in ("p1", "p2"):
        s = []
        for pos in ("b", "a"):
            v = f"{t}_{p}_{pos}"
            s.append(f"{pos}: {100 * (1 - (mean(v, 'DP') - mean('removed', 'DP')) / base):4.0f}%  K {mean(v, 'K'):.2f}")
        print(f"  {t} {p}  " + "  |  ".join(s))
