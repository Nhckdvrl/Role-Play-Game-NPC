"""Analysis of the multi-step trajectory eval (worldgen.py eval).  Per unit type (TB true belief / FB false belief / IGN never saw
the object placed), trajectory length and version (full / view / pos), the probability of choosing the character's BELIEF place
(TB, FB) or the TRUE place (IGN, where the ideal is indifference .5):
  belief, search : ideal TB 1, FB 1 (the belief place), IGN .5
  mislead        : ideal TB 0 and FB 0 (any place but the belief place; in FB the alternative is the true place, so copying the
                   truth and doing the task coincide: read FB-mislead together with TB-mislead), IGN .5
usage: [SPLIT=dev|test] analyze_worldgen.py TAG|PATH.jsonl [...]"""
import json
import math
import os
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/worldgen")
SPLIT = os.environ.get("SPLIT", "dev")
meta = {m["uid"]: m for m in map(json.loads, open(f"{D}/meta_{SPLIT}.jsonl"))}
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    fn = tag if tag.endswith(".jsonl") else f"{D}/runs/{SPLIT}_{tag}.jsonl"
    for l in open(fn):
        o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:6]); v, task, mode, wf = f[6:]
        m = meta[uid]; pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); pA = pa / ((pa + pb) or 1)
        p_first = pA if wf == "1" else 1 - pA   # P(choose cands[0]) ; cands[0] = belief place (TB / FB) or truth (IGN)
        typ = "FB" if m["false_belief"] else ("IGN" if m["belief"] is None else "TB")
        acc[(typ, m["L"], v, task, mode)].append(p_first)
    mean = lambda x: sum(x) / len(x) if x else float("nan")
    print(f"## worldgen {tag}: P(choose belief place) [IGN: P(choose true place)], P and EU pooled where present")
    for typ in ("TB", "FB", "IGN"):
        for task in ("belief", "search", "mislead"):
            row = []
            for v in ("full", "view", "pos"):
                cells = []
                for L in (2, 4, 8):
                    x = acc.get((typ, L, v, task, "P"), []) + acc.get((typ, L, v, task, "EU"), [])
                    cells.append(f"{mean(x):.2f}")
                row.append(f"{v} " + "/".join(cells))
            print(f"  {typ:3s} {task:7s} (L=2/4/8)  " + "   ".join(row))
