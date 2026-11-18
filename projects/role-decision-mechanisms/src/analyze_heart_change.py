"""Analyze E40. usage: analyze_heart_change.py TAG [...]  accuracy w.r.t. the TRUE profile's answer per condition."""
import json
import os
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/heart_change")
meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/change.jsonl")}
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/change_{tag}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]; lp = {L: o[f"lp{L}"] for L in "ABCD"}
        acc[m["cond"]].append(float(max(lp, key=lp.get) == m["correct"]))
    A = {k: sum(v) / len(v) for k, v in acc.items()}
    print(f"## {tag}  " + "  ".join(f"{c} {A[c]:.3f}" for c in ("nomem", "true", "other", "o_then_t", "o_then_t_rev", "t_then_o", "t_then_o_rev")))
