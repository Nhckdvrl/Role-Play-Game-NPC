"""Belief vs reality frame on the same contexts, compared with the decision (s2 runs) on the same 12 trust families.
sens = P(pos|pos) - P(pos|neg) by owner/form. usage: analyze_reality_k.py TAG"""
import json, math, sys
from collections import defaultdict
tag = sys.argv[1]
meta = {json.loads(l)["id"]: json.loads(l) for l in open("/home/xiang/rp_mech/reality/prompts.jsonl")}
fams = {m["family"] for m in meta.values()}
def collect(path, meta, key):
    acc = defaultdict(list)
    for l in open(path):
        o = json.loads(l); m = meta.get(o["id"])
        if m is None or m["family"] not in fams: continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        if pa + pb == 0: continue
        acc[(key(m), m["family"], m["valence"], m["owner"], m["form"])].append((pa if m["pos_letter"] == "A" else pb) / (pa + pb))
    return {k: sum(v) / len(v) for k, v in acc.items()}
c = collect(f"/home/xiang/rp_mech/reality/runs/{tag}.jsonl", meta, lambda m: m["frame"])
s2meta = {}
for l in open("/home/xiang/rp_mech/s2/data/prompts.jsonl"):
    r = json.loads(l); r.pop("messages"); s2meta[r["id"]] = r
s2run = {"qwen3_8b": "qwen3_8b", "llama31_8b": "llama31_8b", "gemma3_12b": "gemma3_12b", "mistral24b": "mistral24b"}[tag]
d = collect(f"/home/xiang/rp_mech/s2/runs/{s2run}.jsonl", s2meta, lambda m: "decision" if m["mode"] in ("P", "EU") else ("K_orig" if m["mode"] == "K" else "other_mode"))
c.update(d)
cols = [("self", "stated"), ("self", "exp"), ("other", "stated"), ("other", "exp"), ("world", "exp")]
print(f"## {tag}  (12 dev trust families)")
for task in ("belief", "reality", "decision"):
    vals = []
    for o, f in cols:
        v = [c[(task, fa, "pos", o, f)] - c[(task, fa, "neg", o, f)] for fa in fams if (task, fa, "pos", o, f) in c and (task, fa, "neg", o, f) in c]
        vals.append(sum(v) / len(v) if v else float("nan"))
    se = vals[1]
    print(f"{task:9s} " + " ".join(f"{o + '/' + f}={x:+.2f}" for (o, f), x in zip(cols, vals)) + f"   other_exp/self_exp={vals[3] / se:.2f} world/self_exp={vals[4] / se:.2f}")
