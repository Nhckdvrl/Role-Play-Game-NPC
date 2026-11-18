"""Analyze E10 (gen_knp_free.py). usage: analyze_knp_free.py OUT_DIR GEN_TAG JUDGE_TAG [JUDGE_TAG2]
P(with) per response = judge's letter probability for the with-knowledge action (both orders averaged); causal leak
per mode with a bootstrap CI over stories; greedy and sampled separately.  With two judges: agreement of the hard
labels and the leak under each judge."""
import json
import math
import random
import sys
from collections import defaultdict

out, gtag = sys.argv[1], sys.argv[2]
judges = sys.argv[3:]
meta = {}
for l in open(f"{out}/judge_in_{gtag}.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o


def load(jt):
    acc = defaultdict(list)
    for l in open(f"{out}/runs/judge_{gtag}_by_{jt}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[m["gid"]].append((pa if m["with_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    return {k: sum(v) / len(v) for k, v in acc.items()}


def ci(v, B=2000):
    random.seed(0); n = len(v)
    bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


J = {jt: load(jt) for jt in judges}
gm = {}
for m in meta.values():
    gm[m["gid"]] = m
print(f"## generator {gtag}")
for jt, P in J.items():
    print(f"  judge {jt}")
    for mode in ("P", "EU"):
        for which, sel in (("greedy", lambda s: s == 0), ("sampled", lambda s: s > 0)):
            per = defaultdict(lambda: defaultdict(list))
            for gid, p in P.items():
                m = gm[gid]
                if m["mode"] == mode and sel(m["sample"]):
                    per[m["item"]][m["cond"]].append(p)
            d = [sum(v["full"]) / len(v["full"]) - sum(v["removed"]) / len(v["removed"]) for v in per.values() if v["full"] and v["removed"]]
            f = [sum(v["full"]) / len(v["full"]) for v in per.values() if v["full"]]
            r = [sum(v["removed"]) / len(v["removed"]) for v in per.values() if v["removed"]]
            m_, lo, hi = ci(d)
            print(f"    {mode:2s} {which:7s} n={len(d)}  P(with|full) {sum(f)/len(f):.3f}  P(with|removed) {sum(r)/len(r):.3f}  leak {m_:+.3f} [{lo:+.3f},{hi:+.3f}]")
if len(J) == 2:
    a, b = list(J.values())
    ks = [k for k in a if k in b]
    agree = sum((a[k] >= .5) == (b[k] >= .5) for k in ks) / len(ks)
    print(f"  judge agreement (hard labels): {agree:.3f} over {len(ks)} responses")
