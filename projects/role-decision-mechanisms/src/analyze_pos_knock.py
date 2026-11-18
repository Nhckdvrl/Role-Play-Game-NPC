"""Analyze E28 (mech_pos_knock.py). usage: analyze_pos_knock.py TAG [TAG ...]
Per version x question (DP = decision P(with), K = P(knows)): mean p, signed change under knock_all / knock_late,
attention mass to clause and S at the final position (mean over layers)."""
import json
import os
import sys
from collections import defaultdict

O = os.path.expanduser("~/rp_mech/knp_posmech")
for tag in sys.argv[1:]:
    g = defaultdict(list)
    for l in open(f"{O}/{tag}.jsonl"):
        o = json.loads(l); g[(o["ver"], o["q"])].append(o)
    print(f"## {tag}")
    for v in ("acc_p1_b", "acc_p1_a", "lab_p1_b", "lab_p1_a", "tru_p1_b", "tru_p1_a"):
        s = []
        for q in ("DP", "K"):
            r = g[(v, q)]; n = len(r)
            if not n:
                continue
            p = sum(o["p"] for o in r) / n
            da = sum(o["knock_all"] - o["p"] for o in r) / n
            dl = sum(o["knock_late"] - o["p"] for o in r) / n
            ac = sum(sum(o["att_clause"]) / len(o["att_clause"]) for o in r) / n
            aS = sum(sum(o["att_S"]) / len(o["att_S"]) for o in r) / n
            s.append(f"{q}: p {p:.3f} knock_all {da:+.3f} knock_late {dl:+.3f} att cl {ac:.4f} S {aS:.4f}")
        print(f"  {v:9s} " + "  |  ".join(s))
