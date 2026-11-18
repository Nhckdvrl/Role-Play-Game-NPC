"""Analyze E34. usage: analyze_track.py JUDGE_TAG [...]  -> per prompt: P(No | full) = hit, P(Yes | saw), P(Yes | told)."""
import json
import os
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/knp_track")
for tag in sys.argv[1:]:
    g = defaultdict(list); unp = 0; tw = defaultdict(list)
    for l in open(f"{D}/track_{tag}.jsonl"):
        o = json.loads(l)
        if o["ans"] is None:
            unp += 1; continue
        g[(o["prompt"], o["ver"])].append(o["ans"]); tw[o["prompt"]].append(o["think_words"])
    print(f"## {tag} (unparsed {unp})")
    for p in ("plain", "track"):
        f = lambda v, a: sum(x == a for x in g[(p, v)]) / max(1, len(g[(p, v)]))
        print(f"  {p:5s} hit (No|full) {f('full', 'B'):.3f}   correct Yes|saw {f('saw', 'A'):.3f}   correct Yes|told {f('told', 'A'):.3f}   think words {sum(tw[p]) / max(1, len(tw[p])):.0f}")
