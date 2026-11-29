"""Transfer diagnosis v2 (build_diag2.py): per checkpoint, per held-out interface x narrative, P(belief place) for false-belief
units (FB, ideal ~1), P(true place) for ignorance units (IGN, ideal .5), P(belief place) for true-belief units (TB).
Also the v1 train interface / v1 held-out interface from diag.jsonl for reference.  95% intervals: bootstrap over trajectories.
usage: analyze_diag2.py TAG [TAG ...]"""
import json
import math
import os
import random
import sys
from collections import defaultdict

H = os.path.expanduser
meta = {json.loads(l)["uid"]: json.loads(l) for l in open(H("~/rp_mech/worldgen/meta_test.jsonl"))}


def load(fn, acc):
    for l in open(fn):
        o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:6]); narr, iface, task, wf = f[6:]
        if task != "search":
            continue
        m = meta[uid]; pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); p = pa / ((pa + pb) or 1); p0 = p if wf == "1" else 1 - p
        typ = "FB" if m["false_belief"] else ("IGN" if m["belief"] is None else "TB")
        acc[(typ, narr, "v1" + iface if iface in ("train", "natural") else iface)][f[1] + "|" + f[2]].append(p0)


def ci(d, n=1000):
    ks = sorted(d); v = [sum(d[k]) / len(d[k]) for k in ks]; r = random.Random(0)
    bs = sorted(sum(v[r.randrange(len(v))] for _ in v) / len(v) for _ in range(n))
    return sum(v) / len(v), bs[25], bs[974]


IF = ("v1train", "v1natural", "sym", "wrap", "qonly", "newP", "game", "dialog")
for tag in sys.argv[1:]:
    acc = defaultdict(lambda: defaultdict(list))
    load(H(f"~/rp_mech/rewrite/runs/diag_{tag}.jsonl"), acc); load(H(f"~/rp_mech/rewrite/runs/diag2_{tag}.jsonl"), acc)
    print(f"## {tag}   FB P(belief place) [traj CI] | IGN P(true) | TB")
    for i in IF:
        cells = []
        for narr in ("orig", "para", "nat"):
            fb = ci(acc[("FB", narr, i)]); ig = ci(acc[("IGN", narr, i)])[0]; tb = ci(acc[("TB", narr, i)])[0]
            cells.append(f"{narr}: {fb[0]:.2f} [{fb[1]:.2f},{fb[2]:.2f}] {ig:.2f} {tb:.2f}")
        print(f"  {i:9s} " + "   ".join(cells))
    # summary over the six new interfaces
    for narr in ("orig", "para", "nat"):
        vals = [sum(sum(x) / len(x) for x in acc[("FB", narr, i)].values()) / len(acc[("FB", narr, i)]) for i in IF[2:]]
        print(f"  new-6 FB {narr}: mean {sum(vals) / len(vals):.2f} min {min(vals):.2f} max {max(vals):.2f}")
