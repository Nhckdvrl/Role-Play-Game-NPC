"""R5-mech analysis: sens per source and variant (P(target|pos) - P(target|neg), same item), ratios to base self.
usage: analyze_csft_route.py RUN.jsonl [...]"""
import json, sys
from collections import defaultdict
for run in sys.argv[1:]:
    P = defaultdict(dict)
    for l in open(run):
        o = json.loads(l)
        P[(o["item"], o["src"])][o["valence"]] = o["res"]
    V = ["base", "g_ctx", "g_prec", "g_concl", "g_both"]
    print("##", run.split("/")[-1], "items", len({k[0] for k in P}))
    base_self = None
    for v in V:
        s = {}
        for src in ("self", "other", "world"):
            d = [x["pos"][v] - x["neg"][v] for (it, sr), x in P.items() if sr == src and len(x) == 2]
            s[src] = sum(d) / len(d) if d else float("nan")
        if v == "base":
            base_self = s["self"]
        print(f"{v:8s} self {s['self']:+.3f} other {s['other']:+.3f} world {s['world']:+.3f} | other/self {s['other']/s['self']:.2f} world/self {s['world']/s['self']:.2f}")
