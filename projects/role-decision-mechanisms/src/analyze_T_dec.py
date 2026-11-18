"""T set decisions only (P+EU, both costs, formats): sens by owner/form with family bootstrap; letter mass.
usage: analyze_T_dec.py RUN.jsonl [...]"""
import json, math, random, sys
from collections import defaultdict
meta = {}
for l in open("/home/xiang/rp_mech/test/data/prompts.jsonl"):
    r = json.loads(l); r.pop("messages"); meta[r["id"]] = r
cols = [("self", "stated"), ("self", "exp"), ("told", "exp"), ("other", "exp"), ("other", "stated"), ("world", "exp")]
def boot(xs):
    rng = random.Random(0); m = sum(xs) / len(xs)
    b = sorted(sum(rng.choice(xs) for _ in xs) / len(xs) for _ in range(2000)); return f"{m:+.2f} [{b[50]:+.2f},{b[1949]:+.2f}]"
for run in sys.argv[1:]:
    acc, mass = defaultdict(list), []
    for l in open(run):
        o = json.loads(l); m = meta.get(o["id"])
        if m is None or m["mode"] == "K": continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); mass.append(pa + pb)
        if pa + pb == 0: continue
        acc[(m["family"], m["valence"], m["owner"], m["form"])].append((pa if m["pos_letter"] == "A" else pb) / (pa + pb))
    c = {k: sum(v) / len(v) for k, v in acc.items()}
    fams = sorted({k[0] for k in c})
    cells = []
    for o, f in cols:
        per = [c[(fa, "pos", o, f)] - c[(fa, "neg", o, f)] for fa in fams if (fa, "pos", o, f) in c and (fa, "neg", o, f) in c]
        cells.append(boot(per) if per else "n/a")
    print(f"{run.split('/')[-1]:28s} A+B mass {sum(mass) / len(mass):.2f}  " + "  ".join(f"{o}/{f} {x}" for (o, f), x in zip(cols, cells)))
