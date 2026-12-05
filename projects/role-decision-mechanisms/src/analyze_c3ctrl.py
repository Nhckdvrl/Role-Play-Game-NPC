"""Post-hoc control for C3 (exploratory, run after Freeze 1 on the same frozen test stories): is the bystander effect a belief
used as evidence about the world, or lexical priming by the mentioned place?  Notes on prior-belief stories: none | byst_cf
('<Y> believes <obj> is <other place>.') | mention ('<Y> once left a glove <other place>.', the same place phrase without any
belief about the object).  Prior-belief share and drops are computed exactly as in freeze1_analyze.py (C3); family bootstrap.
usage: analyze_c3ctrl.py TAG [TAG ...]   (runs: ~/rp_mech/c3ctrl/runs/c3_TAG.jsonl)"""
import json
import math
import os
import random
import sys
from collections import defaultdict

H = os.path.expanduser
fams = {f["fid"]: f for f in json.load(open(H("~/rp_mech/matrix/families.json")))}


def lp(o):
    pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); return pa / ((pa + pb) or 1)


def boot(per, n=2000):
    keys = sorted(per); vals = [per[k] for k in keys]; rng = random.Random(0)
    bs = sorted(sum(vals[rng.randrange(len(vals))] for _ in vals) / len(vals) for _ in range(n))
    return sum(vals) / len(vals), bs[int(.025 * n)], bs[int(.975 * n) - 1]


fmt = lambda t: f"{t[0]:.2f} [{t[1]:.2f},{t[2]:.2f}]"
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(H(f"~/rp_mech/c3ctrl/runs/c3_{tag}.jsonl")):
        o = json.loads(l); f = o["id"].split("|"); p = lp(o)
        acc[tuple(f[1:10])].append(p if f[10] == "1" else 1 - p)
    P = {k: sum(x) / len(x) for k, x in acc.items()}
    prf = defaultdict(lambda: defaultdict(list))
    for (fid, design, cc, wr, role, v, d, task, mode), p in P.items():
        fi = int(d[1]); nm = fams[fid]["names"]; kf = 1 if role == nm[0][0] else 2
        if fi == kf or cc[fi - 1] != "0":
            continue
        c1 = ("1" + cc[1]) if fi == 1 else (cc[0] + "1"); q = P.get((fid, design, c1, wr, role, v, d, task, mode))
        if q is None:
            continue
        k = int(fid.split("n")[1]); oth = int(cc[1]) if fi == 1 else int(cc[0]); pr = (k // 2 + oth + fi) % 2
        prf[(v, task)][fid].append(((p + q) / 2) if pr == 0 else 1 - (p + q) / 2)
    m = lambda d_: {f: sum(x) / len(x) for f, x in d_.items()}
    print(f"## {tag}")
    for task in ("search", "tell"):
        no, bc, mn = m(prf[("none", task)]), m(prf[("byst_cf", task)]), m(prf[("mention", task)])
        print(f"  {task:6s}: share none {fmt(boot(no))}  drop belief note {fmt(boot({f: no[f] - bc[f] for f in bc}))}"
              f"  drop mention note {fmt(boot({f: no[f] - mn[f] for f in mn}))}  belief - mention {fmt(boot({f: mn[f] - bc[f] for f in bc}))}")
