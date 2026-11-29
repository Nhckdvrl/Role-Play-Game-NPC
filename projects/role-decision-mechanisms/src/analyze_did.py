"""Training-induced person x frame interaction on identical stimuli (DISCUSSION_2026-11-29, round-9 check).
Gamma = (S_FT,3rd - S_base,3rd) - (S_FT,1st - S_base,1st), S = P(belief place) on false-belief units, per pair of person twins
(wrap / p3wrap, dialog / p3dialog, p1game / game); 95% CI by bootstrap over trajectories (stories; units nested).  Also the
per-unit spread of P(true place) on ignorance units (mean |P - .5|), to check that the .5 average is not a mix of 0s and 1s.
usage: analyze_did.py NARR TAG [TAG ...]   (NARR = orig | para | nat)"""
import json, math, os, random, sys
from collections import defaultdict
H = os.path.expanduser
meta = {json.loads(l)["uid"]: json.loads(l) for l in open(H("~/rp_mech/worldgen/meta_test.jsonl"))}
PAIRS = (("wrap", "p3wrap"), ("dialog", "p3dialog"), ("p1game", "game"))


def load(tag):
    acc = defaultdict(list)
    for d in ("diag2", "diag5"):
        for l in open(H(f"~/rp_mech/rewrite/runs/{d}_{tag}.jsonl")):
            o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:6]); m = meta[uid]; narr, iface, task, wf = f[6:]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); p = pa / ((pa + pb) or 1); p = p if wf == "1" else 1 - p
            typ = "FB" if m["false_belief"] else ("IGN" if m["belief"] is None else "TB")
            acc[(typ, narr, iface, uid)].append(p)
    return {k: sum(v) / len(v) for k, v in acc.items()}


narr = sys.argv[1]; base = load(os.environ.get("BASE", "qwen3_8b"))
for tag in sys.argv[2:]:
    ft = load(tag); out = []
    for p1, p3 in PAIRS:
        per = defaultdict(list)   # story -> unit-level gamma
        for (typ, n, i, uid), v in ft.items():
            if typ != "FB" or n != narr or i != p3:
                continue
            g = (v - base[(typ, n, p3, uid)]) - (ft[(typ, n, p1, uid)] - base[(typ, n, p1, uid)])
            per[uid.split("|")[1] + "|" + uid.split("|")[2]].append(g)
        ks = sorted(per); vals = [sum(per[k]) / len(per[k]) for k in ks]; r = random.Random(0)
        bs = sorted(sum(vals[r.randrange(len(vals))] for _ in vals) / len(vals) for _ in range(2000))
        out.append(f"{p1}/{p3} {sum(vals) / len(vals):+.2f} [{bs[50]:+.2f},{bs[1949]:+.2f}]")
    ig = [abs(v - .5) for (typ, n, i, uid), v in ft.items() if typ == "IGN" and n == narr and i in ("wrap", "dialog", "p3wrap")]
    print(f"{tag[12:]:10s} Gamma {'  '.join(out)}   | IGN mean|P(true)-.5| {sum(ig) / len(ig):.2f}")
ig = [abs(v - .5) for (typ, n, i, uid), v in base.items() if typ == "IGN" and n == narr and i in ("wrap", "dialog", "p3wrap")]
print(f"base       IGN mean|P(true)-.5| {sum(ig) / len(ig):.2f}")
