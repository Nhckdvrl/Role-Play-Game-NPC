"""Audit round 3 (2026-11-20): more samples for the buckets that dominate the variance of the round-2 estimates.
Same population, buckets, auditor prompt and weights as round 2 (build_audit2.py); items already audited in rounds 1-2
are excluded.  Allocation per (experiment, condition): Neyman, n_h proportional to W_h * sqrt(p_h (1 - p_h)), with p_h
estimated from the round-2 Sonnet labels ((yes + 0.5) / (n + 1)) and a per-condition budget of round-2 n + EXTRA; the
extra per bucket is max(0, optimal - already sampled), capped by what is left in the bucket.  Items are shuffled so
that a partial run already covers every condition.
usage: build_audit3.py [EXTRA=70] -> ~/rp_mech/audit3/all.jsonl, weights.json (copy of round 2), blind/chunk_XX.txt"""
import glob
import json
import math
import os
import random
import shutil
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_audit2 import R, bucket, build_pool, items, prompt, view  # noqa: E402

OUT = f"{R}/audit3"
EXTRA = int(sys.argv[1]) if len(sys.argv) > 1 else 70
BK = ("Q+G+", "Q+G-", "Q-G+", "Q-G-")


def main():
    os.makedirs(f"{OUT}/blind", exist_ok=True)
    rnd = random.Random(3)
    prev = {json.loads(l)["gid"] for l in open(f"{R}/audit/men.jsonl")}
    a2 = [json.loads(l) for l in open(f"{R}/audit2/all.jsonl")]
    done = {r["gid"] for r in a2} | {f"e22|{g}" for g in prev}
    son = {}
    for f in glob.glob(f"{R}/audit2/runs/sonnet_chunk_*.jsonl"):
        for l in open(f):
            o = json.loads(l); son[o["id"]] = o.get("answer")
    n2 = Counter((r["exp"], r["cond"], r["bucket"]) for r in a2)
    y2 = Counter((r["exp"], r["cond"], r["bucket"]) for r in a2 if son.get(r["id"]) == "YES")
    W = json.load(open(f"{R}/audit2/weights.json"))
    pool = build_pool(prev)
    chosen, plan = [], {}
    for key, v in sorted(pool.items()):
        by = defaultdict(list)
        for p in v:
            if p["gid"] not in done:
                by[bucket(p)].append(p)
        w = W["|".join(key)]
        ph = {b: (y2[(*key, b)] + .5) / (n2[(*key, b)] + 1) for b in BK}
        score = {b: w.get(b, 0) * math.sqrt(ph[b] * (1 - ph[b])) for b in BK}
        budget = sum(n2[(*key, b)] for b in BK) + EXTRA
        opt = {b: budget * score[b] / sum(score.values()) for b in BK}
        extra = {b: min(len(by[b]), max(0, round(opt[b]) - n2[(*key, b)])) for b in BK}
        plan["|".join(key)] = extra
        for b, k in extra.items():
            for p in rnd.sample(by[b], k):
                chosen.append(dict(p, exp=key[0], bucket=b))
    rnd.shuffle(chosen)
    with open(f"{OUT}/all.jsonl", "w") as fo:
        for k, p in enumerate(chosen):
            it = items[p["item"]]; nar, note = view(p["exp"], p["cond"], it)
            fo.write(json.dumps(dict(id=f"a3|{k}", **{x: p[x] for x in ("gid", "exp", "npc", "item", "cond", "bucket", "q", "g")},
                                     messages=[{"role": "user", "content": prompt(it, nar, note, p["text"])}])) + "\n")
    shutil.copy(f"{R}/audit2/weights.json", f"{OUT}/weights.json")
    json.dump(plan, open(f"{OUT}/plan.json", "w"), indent=1)
    rows = [json.loads(l) for l in open(f"{OUT}/all.jsonl")]
    for c in range(0, len(rows), 50):
        with open(f"{OUT}/blind/chunk_{c // 50:02d}.txt", "w") as f:
            for r in rows[c:c + 50]:
                f.write(f"===== ITEM {r['id']} =====\n{r['messages'][0]['content']}\n\n")
    print(len(rows), "items in", (len(rows) + 49) // 50, "chunks")
    for k, e in plan.items():
        print(f"  {k:16s} " + "  ".join(f"{b}+{e[b]}" for b in BK))


if __name__ == "__main__":
    main()
