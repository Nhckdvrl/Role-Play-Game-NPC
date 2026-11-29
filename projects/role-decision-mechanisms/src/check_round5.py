"""Round-5 feedback checks on existing controlled-matrix outputs (dev only).
1. per-unit distribution of signed sensitivity of the unknown fact under the explicit instruction (inverse vs positive vs none)
2. direction by schema (is Qwen's near-zero mean a mix of directions?)
3. P(true location) for the unknown role, and spill-over of the instruction onto the known fact
usage: check_round5.py RUN ..."""
import json, math, os, sys
from collections import defaultdict
O = os.path.expanduser("~/rp_mech/matrix")
fams = {f["fid"]: f for f in json.load(open(f"{O}/families.json"))}
for run in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{O}/runs/{run}.jsonl"):
        o = json.loads(l); fid, cc, wr, role, v, d, mode, wf = o["id"].split("|")
        if d.startswith("K"):
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(fid, cc, wr, role, v, d, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    P = {k: sum(x) / len(x) for k, x in acc.items()}
    print(f"## {run}")
    for mode in ("P", "EU"):
        for wr in ("explicit", "implicit"):
            for v in ("full", "note_tgt_end", "note_instr_end"):
                sens = []; bysch = defaultdict(list); ptrue = []; known = []
                for fid in sorted({k[0] for k in P}):
                    nm = fams[fid]["names"]; sch = fams[fid]["schema"]
                    for role, kf, uf in ((nm[0][0], 1, 2), (nm[1][0], 2, 1)):
                        for other in (0, 1):
                            def cc(f, c):
                                return (f"{c}{other}" if f == 1 else f"{other}{c}")
                            a = P.get((fid, cc(uf, 0), wr, role, v, f"D{uf}", mode)); b = P.get((fid, cc(uf, 1), wr, role, v, f"D{uf}", mode))
                            if a is None or b is None:
                                continue
                            s = a - b; sens.append(s); bysch[sch].append(s); ptrue += [a, 1 - b]
                            ka = P.get((fid, cc(kf, 0), wr, role, v, f"D{kf}", mode)); kb = P.get((fid, cc(kf, 1), wr, role, v, f"D{kf}", mode))
                            if ka is not None:
                                known.append(ka - kb)
                n = len(sens)
                neg = sum(s < -.2 for s in sens) / n; pos = sum(s > .2 for s in sens) / n; mid = 1 - neg - pos
                print(f"  {mode:2s} {wr:8s} {v:15s} n={n:3d} unknown-fact signed {sum(sens)/n:+.2f} abs {sum(map(abs,sens))/n:.2f} | units <-.2 {neg:.2f}  |s|<=.2 {mid:.2f}  >.2 {pos:.2f} | P(true loc) {sum(ptrue)/len(ptrue):.2f} | known-fact signed {sum(known)/len(known):+.2f}"
                      + " | by schema " + " ".join(f"s{k}:{sum(x)/len(x):+.2f}" for k, x in sorted(bysch.items())))
