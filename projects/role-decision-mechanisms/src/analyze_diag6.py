"""diag6 (build_diag6.py): framing factorial, restoration variants, character cards, capability preservation.
Decision conditions: FB P(belief place) and IGN mean |P(true) - .5| (per unit).  world_*: P(true place) on FB units (ideal 1).
belief_none: P(belief place) on FB units (ideal 1).  usage: analyze_diag6.py NARR TAG [TAG ...]"""
import json, math, os, sys
from collections import defaultdict
H = os.path.expanduser
meta = {json.loads(l)["uid"]: json.loads(l) for l in open(H("~/rp_mech/worldgen/meta_test.jsonl"))}
DEC = ["pyou_n", "pyou_c", "p3rd_n", "p3rd_c", "narr_n", "narr_c", "none_n", "none_c", "pyou_sem", "pyou_quote", "pyou_sep", "card1", "card3"]
narr = sys.argv[1]
print(f"{'':10s}" + "".join(f"{d:>11s}" for d in DEC) + f"{'world_none':>11s}{'world_pyou':>11s}{'belief':>9s}")
for tag in sys.argv[2:]:
    acc = defaultdict(list)
    for l in open(H(f"~/rp_mech/rewrite/runs/diag6_{tag}.jsonl")):
        o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:6]); m = meta[uid]; n, iface, task, wf = f[6:]
        if n != narr:
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); p = pa / ((pa + pb) or 1); p0 = p if wf == "1" else 1 - p
        typ = "FB" if m["false_belief"] else ("IGN" if m["belief"] is None else "TB")
        acc[(typ, iface, uid)].append(p0)
    U = {k: sum(v) / len(v) for k, v in acc.items()}
    def fb(i): v = [x for (t, j, u), x in U.items() if t == "FB" and j == i]; return sum(v) / len(v)
    def ig(i): v = [abs(x - .5) for (t, j, u), x in U.items() if t == "IGN" and j == i]; return sum(v) / len(v)
    print(f"{(tag[12:] or 'base'):10s}" + "".join(f"  {fb(d):.2f}|{ig(d):.2f}" for d in DEC) + f"{1 - fb('world_none'):11.2f}{1 - fb('world_pyou'):11.2f}{fb('belief_none'):9.2f}")
