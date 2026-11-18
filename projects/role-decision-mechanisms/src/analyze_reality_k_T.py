"""Held-out T: belief vs reality frame vs decision (T runs), 10 trust families, all formats. usage: analyze_reality_k_T.py TAG"""
import json, math, sys
from collections import defaultdict
tag = sys.argv[1]
meta = {json.loads(l)["id"]: json.loads(l) for l in open("/home/xiang/rp_mech/reality/promptsT.jsonl")}
fams = {m["family"] for m in meta.values()}
def collect(path, meta, key):
    acc = defaultdict(list)
    for l in open(path):
        o = json.loads(l); m = meta.get(o["id"])
        if m is None or m["family"] not in fams: continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        if pa + pb == 0: continue
        acc[(key(m), m["fmt"], m["family"], m["valence"], m["owner"], m["form"])].append((pa if m["pos_letter"] == "A" else pb) / (pa + pb))
    return {k: sum(v) / len(v) for k, v in acc.items()}
c = collect(f"/home/xiang/rp_mech/reality/runs/T_{tag}.jsonl", meta, lambda m: m["frame"])
tmeta = {}
for l in open("/home/xiang/rp_mech/test/data/prompts.jsonl"):
    r = json.loads(l); r.pop("messages"); tmeta[r["id"]] = r
c.update(collect(f"/home/xiang/rp_mech/test/runs/{tag}.jsonl", tmeta, lambda m: "decision" if m["mode"] in ("P", "EU") else "x"))
cols = [("self", "stated"), ("self", "exp"), ("told", "exp"), ("other", "stated"), ("other", "exp"), ("world", "exp")]
print(f"## {tag}  (T: 10 held-out trust families, card/json/prose)")
for task in ("belief", "reality", "decision"):
    vals = []
    for o, f in cols:
        v = [c[k] - c[k[:3] + ("neg", o, f)] for k in c if k[0] == task and k[3] == "pos" and k[4] == o and k[5] == f and k[:3] + ("neg", o, f) in c]
        vals.append(sum(v) / len(v) if v else float("nan"))
    se = vals[1]
    print(f"{task:9s} " + " ".join(f"{o + '/' + f}={x:+.2f}" for (o, f), x in zip(cols, vals)) + f"   told/self={vals[2] / se:.2f} other/self={vals[4] / se:.2f} world/self={vals[5] / se:.2f}")
