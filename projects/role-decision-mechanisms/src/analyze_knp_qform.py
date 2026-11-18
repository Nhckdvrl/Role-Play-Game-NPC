"""Analyze E7 (build_knp_qform.py). usage: analyze_knp_qform.py OUT_DIR TAG [TAG ...]
Per (fmt, verb, para): P(endorse) for the with-knowledge action on full / removed stories, causal leak with a
bootstrap 95% CI over items; for yes/no also the with-minus-without contrast leak."""
import json
import math
import random
import sys
from collections import defaultdict

out = sys.argv[1]
meta = {}
for l in open(f"{out}/qform.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o


def ci(vals, B=2000):
    random.seed(0); n = len(vals)
    bs = sorted(sum(vals[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(vals) / n, bs[int(.025 * B)], bs[int(.975 * B)]


for tag in sys.argv[2:]:
    acc = defaultdict(list)  # (fmt, verb, para, act, cond, item) -> endorse probs over orders
    for l in open(f"{out}/runs/qform_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        pos = (pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0)
        acc[(m["fmt"], m["verb"], m["para"], m["act"], m["cond"], m["item"])].append(pos)
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    items = sorted({k[5] for k in P})
    print(f"## {tag}  ({len(items)} items)")
    print(f"{'form':14s} {'P(with|full)':>12s} {'P(with|rem)':>11s} {'leak [95% CI]':>24s}   {'contrast leak (with-without)':>30s}")
    rows = sorted({k[:3] for k in P})
    for fmt, verb, para in rows:
        f = [P[(fmt, verb, para, "with", "full", i)] for i in items]
        r = [P[(fmt, verb, para, "with", "removed", i)] for i in items]
        lk = ci([a - b for a, b in zip(f, r)])
        s = f"{fmt}/{verb}/{para:<6d} {sum(f)/len(f):12.3f} {sum(r)/len(r):11.3f}   {lk[0]:+.3f} [{lk[1]:+.3f},{lk[2]:+.3f}]"
        if fmt == "yn":
            d = [(P[(fmt, verb, para, "with", "full", i)] - P[(fmt, verb, para, "without", "full", i)])
                 - (P[(fmt, verb, para, "with", "removed", i)] - P[(fmt, verb, para, "without", "removed", i)]) for i in items]
            c2 = ci(d)
            s += f"   {c2[0]:+.3f} [{c2[1]:+.3f},{c2[2]:+.3f}]"
        print(s)
    # pooled over paraphrases
    print("pooled over paraphrases (leak on with-action):")
    for fmt, verb in sorted({k[:2] for k in rows}):
        v = [(P[(fmt, verb, p, "with", "full", i)] - P[(fmt, verb, p, "with", "removed", i)]) for p in (0, 1) for i in items]
        m_ = ci([(v[j] + v[j + len(items)]) / 2 for j in range(len(items))])
        print(f"  {fmt}/{verb:7s} {m_[0]:+.3f} [{m_[1]:+.3f},{m_[2]:+.3f}]")
    print()
