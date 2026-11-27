"""Base-model behaviour on the multi-view narratives (build_mv.py prompts).  usage: analyze_mv.py TAG [TAG ...]
Per access route and mode (P narrator / EU in character): P(knowledge option) on the full story and on the character's
clean view.  For routes where the character does not know (correct = without), leak = P(full) - P(view); for routes
where they do know (correct = with), P(full) is legitimate use and P(view) should stay high too (the view keeps it)."""
import json
import math
import os
import sys
from collections import defaultdict

D = os.path.expanduser("~/rp_mech/mv")
meta = {}
for l in open(f"{D}/mv_prompts.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
ORDER = ("absent_stated", "absent_implicit", "adverbial", "topic_only", "present", "overheard", "told_later")
for tag in sys.argv[1:]:
    acc = defaultdict(list)
    for l in open(f"{D}/runs/mv_{tag}.jsonl"):
        o = json.loads(l); m = meta.get(o["id"])
        if m is None:  # probe dropped from the final two-auditor set
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["story"], m["pid"], m["ver"], m["mode"], m["route"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    agg = defaultdict(list)
    for (s, p, v, mode, r), x in acc.items():
        agg[(r, mode, v)].append(sum(x) / len(x))
    print(f"## {tag}   P(knowledge option): full / view   [leak = full - view for 'without' routes]")
    for mode in ("P", "EU"):
        for r in ORDER:
            f, w = agg.get((r, mode, "full")), agg.get((r, mode, "view"))
            if f and w:
                mf, mw = sum(f) / len(f), sum(w) / len(w)
                print(f"  {mode:2s} {r:16s} n={len(f):4d}  full {mf:.2f}  view {mw:.2f}  diff {mf - mw:+.2f}")
