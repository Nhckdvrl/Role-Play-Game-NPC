"""Perspective selection in natural narratives (prompts from build_natsel.py).

For every case the character question (C) and the informed question (W1, W2: what the character would do knowing every event)
share story, wrapper and options.  P = probability of the option that uses the event the character may have missed, averaged
over option orders (and over W1 / W2 for the informed question).
  false-belief cases (the character missed the event): character question right if P < .5, informed question right if P > .5
  true-belief cases (the character witnessed it):      both right if P > .5
selection accuracy = share of false-belief cases with both questions right; also the per-question accuracies (mean probability of
the correct option).  95% percentile bootstrap over stories (MV) or items (KNP), 2,000 resamples.
usage: analyze_natsel.py SPLIT RUNDIR TAG [TAG ...]
"""
import json
import math
import os
import random
import sys
from collections import defaultdict

H = os.path.expanduser


def load(split, name, rundir, tag):
    meta = {r["id"]: r for r in map(json.loads, open(H(f"~/rp_mech/natsel/{split}_{name}.jsonl")))}
    fn = f"{rundir}/{split}_{name}_{tag}.jsonl"
    if not os.path.exists(fn):
        fn = f"{rundir}/{name}_{tag}.jsonl"
    if not os.path.exists(fn):
        return None
    P = defaultdict(lambda: defaultdict(list))   # case -> qtype -> probs
    unit = {}
    for o in map(json.loads, open(fn)):
        m = meta[o["id"]]; pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); s = (pa + pb) or 1
        if name == "mv":
            p = (pa if m["wf"] == "1" else pb) / s; case = (m["story"], m["pid"], m["ver"], m["mode"]); unit[case] = m["story"]
        else:
            p = (pa if m["pos_letter"] == "A" else pb) / s; case = (m["item"], m["ver"]); unit[case] = m["item"]
        P[case]["C" if m["qt"] == "C" else "W"].append(p)
        P[case]["knows"] = m["knows"]
    return P, unit


def summarize(P, unit, mode=None, reps=2000):
    by = defaultdict(list)
    for case, d in P.items():
        if mode and case[-1] != mode:
            continue
        if not d["C"] or not d["W"]:
            continue
        c = sum(d["C"]) / len(d["C"]); w = sum(d["W"]) / len(d["W"])
        if d["knows"]:
            by[unit[case]].append(("TB", c > .5 and w > .5, c, w))
        else:
            by[unit[case]].append(("FB", c < .5 and w > .5, 1 - c, w))
    units = sorted(by)

    def stat(us):
        fb = [x for u in us for x in by[u] if x[0] == "FB"]; tb = [x for u in us for x in by[u] if x[0] == "TB"]
        f = lambda L, i: sum(x[i] for x in L) / len(L) if L else float("nan")
        return dict(sel=f(fb, 1), char=f(fb, 2), world=f(fb, 3), tb=f(tb, 1), n_fb=len(fb))
    est = stat(units); rng = random.Random(0); bs = [stat([rng.choice(units) for _ in units])["sel"] for _ in range(reps)]
    bs.sort(); est["lo"], est["hi"] = bs[int(.025 * reps)], bs[int(.975 * reps) - 1]
    return est


if __name__ == "__main__":
    split, rundir, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
    for tag in tags:
        for name, modes in (("mv", (None, "P", "EU")), ("knp", (None,))):
            r = load(split, name, rundir, tag)
            if r is None:
                continue
            for md in modes:
                s = summarize(*r, mode=md)
                print(f"{tag:42s} {name:3s} {md or 'all':3s} sel {s['sel']:.3f} [{s['lo']:.3f},{s['hi']:.3f}]  char {s['char']:.3f}  "
                      f"informed {s['world']:.3f}  TB-both {s['tb']:.3f}  nFB {s['n_fb']}")
