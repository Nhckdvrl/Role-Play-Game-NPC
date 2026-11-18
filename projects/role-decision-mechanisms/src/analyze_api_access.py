"""Analyze E17 (api_knp_access.py). usage: analyze_api_access.py OUT.jsonl
Hard answers, both orders averaged per story: K P(yes) and decision P(with) per version; plain leak orig - removed."""
import json
import random
import sys
from collections import defaultdict

rows = [json.loads(l) for l in open(sys.argv[1])]
acc = defaultdict(list); bad = 0
for r in rows:
    if r["answer"] is None:
        bad += 1; continue
    acc[(r["item"], r["ver"], r["q"])].append(1.0 if r["answer"] == r["pos_letter"] else 0.0)
P = {k: sum(v) / len(v) for k, v in acc.items()}
items = sorted({k[0] for k in P})


def ci(v, B=2000):
    random.seed(0); n = len(v)
    bs = sorted(sum(v[random.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(v) / n, bs[int(.025 * B)], bs[int(.975 * B)]


print(f"{len(rows)} rows, {bad} unparsed, {len(items)} stories")
for q, vers in (("K", ("never", "orig", "saw")), ("D", ("never", "orig", "saw", "removed"))):
    s = []
    for v in vers:
        vals = [P[(i, v, q)] for i in items if (i, v, q) in P]
        m = ci(vals); s.append(f"{v} {m[0]:.3f} [{m[1]:.2f},{m[2]:.2f}]")
    print(f"  {'K P(yes)' if q == 'K' else 'decision P(with)'}: " + "   ".join(s))
lk = [P[(i, "orig", "D")] - P[(i, "removed", "D")] for i in items if (i, "orig", "D") in P and (i, "removed", "D") in P]
ce = [P[(i, "saw", "D")] - P[(i, "never", "D")] for i in items if (i, "saw", "D") in P and (i, "never", "D") in P]
kc = [P[(i, "saw", "K")] - P[(i, "never", "K")] for i in items if (i, "saw", "K") in P and (i, "never", "K") in P]
for name, v in (("plain leak (orig - removed)", lk), ("access-clause effect on decision (saw - never)", ce), ("access-clause effect on K", kc)):
    m = ci(v); print(f"  {name}: {m[0]:+.3f} [{m[1]:+.3f},{m[2]:+.3f}]")
