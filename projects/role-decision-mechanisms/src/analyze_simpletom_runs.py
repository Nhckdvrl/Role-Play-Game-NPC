"""P(good) per kind and template for any run over SimpleToM s1-format rows (e.g. cSFT generation runs).
usage: analyze_simpletom_runs.py RUN.jsonl [...]"""
import json, math, sys
from collections import defaultdict
meta = {json.loads(l)["id"]: json.loads(l) for l in open("/home/xiang/rp_mech/simpletom/s1.jsonl")}
for run in sys.argv[1:]:
    per = defaultdict(list); mass = defaultdict(list)
    for l in open(run):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        per[(m["kind"], m["tpl"], m["story_id"])].append((pa if m["good_letter"] == "A" else pb) / ((pa + pb) or 1.0)); mass[(m["kind"], m["tpl"])].append(pa + pb)
    print("##", run.split("/")[-1])
    for tpl in ("T1", "T2"):
        line = []
        for k in ("K", "D", "D_del"):
            xs = [sum(v) / len(v) for (kk, tt, s), v in per.items() if kk == k and tt == tpl]
            if xs:
                line.append(f"{k} {sum(xs)/len(xs):.3f} (mass {sum(mass[(k, tpl)])/len(mass[(k, tpl)]):.2f})")
        print(f"  {tpl}: " + "  ".join(line))
