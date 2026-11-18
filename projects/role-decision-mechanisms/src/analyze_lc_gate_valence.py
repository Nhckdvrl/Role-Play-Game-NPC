"""E5e: sens = P(X|pos) - P(X|neg) per source for base / gate_k / gate_all; ratios to self (base self).
usage: analyze_lc_gate_valence.py RUN.jsonl [...]"""
import json, sys
from collections import defaultdict
for run in sys.argv[1:]:
    rows = [json.loads(l) for l in open(run)]
    P = defaultdict(dict); frac = defaultdict(list)
    for r in rows:
        P[(r["item"], r["src"])][r["valence"]] = r["res"]; frac[r["src"]].append(r["k_yes"] < 0.5)
    print(f"## {run.split('/')[-1]}  items={len({k[0] for k in P})}  share gated by K: " + " ".join(f"{s} {sum(v) / len(v):.2f}" for s, v in frac.items()))
    for var in ("base", "gate_k", "gate_all"):
        s = {}
        for src in ("self", "other", "world"):
            v = [c["pos"][var] - c["neg"][var] for (i, ss), c in P.items() if ss == src and len(c) == 2]
            s[src] = sum(v) / len(v)
        print(f"{var:9s} self {s['self']:+.3f} other {s['other']:+.3f} world {s['world']:+.3f} | other/self {s['other'] / s['self']:.2f} world/self {s['world'] / s['self']:.2f}")
