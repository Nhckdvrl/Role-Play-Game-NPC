"""Summarise mech_das_frame output: logit sens by owner/form for K (reality, belief, patched, random) and for the
decision transfer (plain, patched, random). usage: mech_das_frame_analyze.py OUT.jsonl [...]"""
import json, sys
from collections import defaultdict
for path in sys.argv[1:]:
    rows = [json.loads(l) for l in open(path)]
    print(f"== {path.split('/')[-1]}")
    for task, keys in (("K", ("reality", "belief", "patched", "random")), ("decision", ("plain", "patched", "random"))):
        cells = defaultdict(dict)
        for r in rows:
            if r["task"] == task:
                cells[(r["owner"], r["form"], r["family"], r.get("conv"), r["pos_letter"])][r["valence"]] = r
        for k in keys:
            out = {}
            for o, f in (("self", "stated"), ("self", "exp"), ("other", "stated"), ("other", "exp"), ("world", "exp")):
                v = [c["pos"][k] - c["neg"][k] for (oo, ff, *_), c in cells.items() if oo == o and ff == f and len(c) == 2]
                out[f"{o}/{f}"] = sum(v) / len(v) if v else float("nan")
            print(f"{task:8s} {k:8s} " + "  ".join(f"{kk}={vv:+.2f}" for kk, vv in out.items()) + f"   other_exp/self_exp={out['other/exp'] / out['self/exp']:.2f}  world/self_exp={out['world/exp'] / out['self/exp']:.2f}")
