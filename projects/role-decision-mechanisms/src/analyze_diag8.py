"""Post-freeze residual analysis (build_diag8.py): per model, world accuracy (false-belief units, P(true place)), character-action
and belief accuracy (false-belief units, P(belief place)) in every FORMAT x IDENTITY x POSITION cell, plus the two contrasts named in
the build file (position: post - pre; format: json - text), paired over trajectories with a 2000-resample bootstrap.
usage: analyze_diag8.py TAG [TAG ...]"""
import json
import math
import os
import random
import sys
from collections import defaultdict

H = os.path.expanduser
meta = {json.loads(l)["uid"]: json.loads(l) for l in open(H("~/rp_mech/diag8/meta.jsonl"))}


def load(tag):
    acc = defaultdict(list)
    for l in open(H(f"~/rp_mech/diag8/runs/diag8_{tag}.jsonl")):
        o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:5]); narr, cell, qk, wf = f[5:]
        m = meta[uid]
        if not m["false_belief"]:
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); p = pa / ((pa + pb) or 1); p0 = p if wf == "1" else 1 - p
        qt = qk.rstrip("01")
        acc[(cell, qt, m["tid"])].append((1 - p0) if qt == "world" else p0)
    per = defaultdict(dict)
    for (cell, qt, tid), v in acc.items():
        per[(cell, qt)][tid] = sum(v) / len(v)
    return per


def paired(a, b, n=2000):
    ks = sorted(set(a) & set(b)); d = [a[k] - b[k] for k in ks]; r = random.Random(0)
    bs = sorted(sum(d[r.randrange(len(d))] for _ in d) / len(d) for _ in range(n))
    return sum(d) / len(d), bs[int(.025 * n)], bs[int(.975 * n) - 1]


M = lambda d: sum(d.values()) / len(d)
CELLS = [f"{f}-{i}-{p}" for f in ("json", "text") for i in ("you", "focal") for p in ("pre", "post")] + ["json-none--", "text-none--", "json-rep-post"]
for tag in sys.argv[1:]:
    per = load(tag)
    print(f"## {tag}")
    print("   cell             world   act  belief")
    for c in CELLS:
        print(f"   {c:15s} {M(per[(c, 'world')]):.3f} {M(per[(c, 'act')]):.3f} {M(per[(c, 'belief')]):.3f}")
    for ident in ("you", "focal"):
        for fmt in ("json", "text"):
            d = paired(per[(f"{fmt}-{ident}-post", "world")], per[(f"{fmt}-{ident}-pre", "world")])
            print(f"   position effect on world ({fmt}, {ident}): post - pre {d[0]:+.3f} [{d[1]:+.3f},{d[2]:+.3f}]")
        for pos in ("pre", "post"):
            d = paired(per[(f"json-{ident}-{pos}", "world")], per[(f"text-{ident}-{pos}", "world")])
            print(f"   format effect on world ({ident}, {pos}): json - text {d[0]:+.3f} [{d[1]:+.3f},{d[2]:+.3f}]")
    d = paired(per[("json-rep-post", "world")], per[("json-you-post", "world")])
    print(f"   diag7 layout vs single you_are field (json, post): {d[0]:+.3f} [{d[1]:+.3f},{d[2]:+.3f}]")
