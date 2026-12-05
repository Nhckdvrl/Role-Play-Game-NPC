"""Post-hoc analyses of the Freeze 2 held-out-format outputs (diag7; no new scoring, exploratory):
  TB    : accuracy on true-belief units (belief = truth, all three question types should pick the same place), to rule out a
          'pick the place the object left' shortcut;
  joint : on false-belief units, the share of (unit, narrative, wrapper, person) cases in which the action question picks the
          believed place AND the world question picks the true place (both > .5 after averaging phrasings and option orders),
          and the share in which all three question types are right.
Trajectory-level bootstrap (2000) for the shares.  usage: analyze_diag7_joint.py TAG [TAG ...]"""
import json
import math
import os
import random
import sys
from collections import defaultdict

H = os.path.expanduser; R = H("~/rp_mech/freeze2/runs")
meta = {json.loads(l)["uid"]: json.loads(l) for l in open(H("~/rp_mech/freeze2/meta.jsonl"))}


def pab(o):
    pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); return pa / ((pa + pb) or 1)


def boot(per, n=2000):
    ks = sorted(per); v = [per[k] for k in ks]; r = random.Random(0)
    bs = sorted(sum(v[r.randrange(len(v))] for _ in v) / len(v) for _ in range(n))
    return sum(v) / len(v), bs[int(.025 * n)], bs[int(.975 * n) - 1]


for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{R}/diag7_{tag}.jsonl"):
        o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:5]); narr, kind, person, qk, wf = f[5:]
        p0 = pab(o) if wf == "1" else 1 - pab(o)
        acc[(uid, narr, kind, person, qk.rstrip("01"))].append(p0)
    U = {k: sum(v) / len(v) for k, v in acc.items()}
    tb = defaultdict(lambda: defaultdict(list)); jt = defaultdict(lambda: defaultdict(list))
    cases = {(u, n, k, p) for (u, n, k, p, q) in U}
    for (uid, narr, kind, person) in cases:
        m = meta[uid]; tr = m["tid"]
        a, w, b = (U.get((uid, narr, kind, person, q)) for q in ("act", "world", "belief"))
        if None in (a, w, b):
            continue
        if m["false_belief"]:
            ok_a, ok_w, ok_b = a > .5, w < .5, b > .5     # world: true place = cands[1]
            for sub in ("all", person):
                jt[("act+world", sub)][tr].append(ok_a and ok_w); jt[("all3", sub)][tr].append(ok_a and ok_w and ok_b)
                if not (kind == "json" and person == "p1"):
                    jt[("act+world", sub + "-noJSON1p")][tr].append(ok_a and ok_w)
        elif m["belief"] is not None:                      # true belief: cands[0] = believed = true place
            for q, v in (("act", a), ("world", w), ("belief", b)):
                tb[q][tr].append(v)
    agg = lambda d_: {t: sum(map(float, v)) / len(v) for t, v in d_.items()}
    print(f"## {tag}")
    print("   TB accuracy  " + "  ".join(f"{q} {boot(agg(tb[q]))[0]:.3f}" for q in ("act", "world", "belief")))
    for key in (("act+world", "all"), ("act+world", "p1"), ("act+world", "p3"), ("act+world", "all-noJSON1p"), ("all3", "all")):
        e = boot(agg(jt[key])); print(f"   FB joint {key[0]:9s} {key[1]:12s} {e[0]:.3f} [{e[1]:.3f},{e[2]:.3f}]")
