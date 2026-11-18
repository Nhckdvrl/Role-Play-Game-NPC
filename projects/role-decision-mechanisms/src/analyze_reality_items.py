"""Item-level F1: across (family, format, owner) cells of the T set (10 trust families, 3 formats, owners
other/world exp and other stated), does the DECISION's sensitivity track the REALITY question's or the BELIEF
question's? Pearson r across cells, per model. usage: analyze_reality_items.py TAG [...]"""
import json, math, sys
from collections import defaultdict
meta = {json.loads(l)["id"]: json.loads(l) for l in open("/home/xiang/rp_mech/reality/promptsT.jsonl")}
fams = {m["family"] for m in meta.values()}
tmeta = {}
for l in open("/home/xiang/rp_mech/test/data/prompts.jsonl"):
    r = json.loads(l); r.pop("messages"); tmeta[r["id"]] = r
def collect(path, meta, key):
    acc = defaultdict(list)
    for l in open(path):
        o = json.loads(l); m = meta.get(o["id"])
        if m is None or m["family"] not in fams: continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        if pa + pb == 0: continue
        acc[(key(m), m["fmt"], m["family"], m["valence"], m["owner"], m["form"])].append((pa if m["pos_letter"] == "A" else pb) / (pa + pb))
    return {k: sum(v) / len(v) for k, v in acc.items()}
def pearson(a, b):
    n = len(a); ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a)); sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else float("nan")
for tag in sys.argv[1:]:
    c = collect(f"/home/xiang/rp_mech/reality/runs/T_{tag}.jsonl", meta, lambda m: m["frame"])
    c.update(collect(f"/home/xiang/rp_mech/test/runs/{tag}.jsonl", tmeta, lambda m: "decision" if m["mode"] in ("P", "EU") else "x"))
    S = defaultdict(dict)
    for k, v in c.items():
        if k[3] != "pos": continue
        kn = k[:3] + ("neg",) + k[4:]
        if kn in c and k[4] in ("self", "other", "world", "told"):
            S[(k[1], k[2], k[4], k[5])][k[0]] = v - c[kn]
    cells = [s for s in S.values() if all(t in s for t in ("belief", "reality", "decision"))]
    inacc = [s for (fmt, fam, o, f), s in S.items() if o in ("other", "world") and all(t in s for t in ("belief", "reality", "decision"))]
    d = [s["decision"] for s in inacc]; b = [s["belief"] for s in inacc]; r = [s["reality"] for s in inacc]
    print(f"{tag:12s} inaccessible cells n={len(inacc)}: r(decision, reality)={pearson(d, r):+.2f}  r(decision, belief)={pearson(d, b):+.2f}  "
          f"| all cells n={len(cells)}: r(dec, reality)={pearson([s['decision'] for s in cells], [s['reality'] for s in cells]):+.2f}  r(dec, belief)={pearson([s['decision'] for s in cells], [s['belief'] for s in cells]):+.2f}")
