"""Analyze E39. usage: analyze_heart_drift.py TAG [...]"""
import json
import os
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/heart_drift")
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/drift_{tag}.jsonl"):
        o = json.loads(l); lp = {L: o[f"lp{L}"] for L in "ABCD"}
        acc[o["cond"]].append(float(max(lp, key=lp.get) == o["correct"]))
    A = {k: sum(v) / len(v) for k, v in acc.items()}
    print(f"## {tag}  nomem t0 {A['nomem_t0']:.3f} t6 {A['nomem_t6']:.3f} | prof t0 {A['prof_t0']:.3f} (gain {A['prof_t0'] - A['nomem_t0']:+.3f})  "
          f"prof t6 {A['prof_t6']:.3f} (gain {A['prof_t6'] - A['nomem_t6']:+.3f})  prof t6 restated {A['prof_t6_re']:.3f} (gain {A['prof_t6_re'] - A['nomem_t6']:+.3f})")
