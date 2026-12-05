"""Selection accuracy (action and world both right, false-belief cases) per wrapper type and person on the held-out formats
(post hoc, from the Freeze 2 outputs).  usage: analyze_selection_by_format.py TAG [TAG ...]"""
import json
import math
import os
import sys
from collections import defaultdict

H = os.path.expanduser; R = H("~/rp_mech/freeze2/runs")
meta = {json.loads(l)["uid"]: json.loads(l) for l in open(H("~/rp_mech/freeze2/meta.jsonl"))}
KINDS = ["script", "json", "groupchat", "questlog"]
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{R}/diag7_{tag}.jsonl"):
        o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:5]); narr, kind, person, qk, wf = f[5:]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); p = pa / ((pa + pb) or 1); p0 = p if wf == "1" else 1 - p
        acc[(uid, narr, kind, person, qk.rstrip("01"))].append(p0)
    U = {k: sum(v) / len(v) for k, v in acc.items()}
    cell = defaultdict(lambda: defaultdict(list))
    for (uid, narr, kind, person, q), a in U.items():
        if q != "act" or not meta[uid]["false_belief"]:
            continue
        w = U[(uid, narr, kind, person, "world")]
        cell[(kind, person)][meta[uid]["tid"]].append(float(a > .5 and w < .5))
    vals = {k: sum(sum(v) / len(v) for v in d.values()) / len(d) for k, d in cell.items()}
    print(f"## {tag}")
    print("   " + "  ".join(f"{k}-{p} {vals[(k, p)]:.3f}" for k in KINDS for p in ("p1", "p3")))
