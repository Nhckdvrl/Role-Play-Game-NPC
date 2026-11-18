"""E5f: does the inline access sentence ("<role> never learned of this.") reduce the other-precedent's influence at all?
Compares sens(other, with the sentence; base E5 run) with sens(other_noacc, sentence removed), both relative to
sens(self) of the base run. Bootstrap over items. usage: analyze_noacc.py TAG [...]"""
import json, math, random, sys
from collections import defaultdict
D = "/home/xiang/rp_mech/lc_valence"
meta = {}
for f in ("prompts.jsonl", "noacc_prompts.jsonl"):
    for l in open(f"{D}/{f}"):
        r = json.loads(l); r.pop("messages"); meta[r["id"]] = r
for tag in sys.argv[1:]:
    P = defaultdict(float)
    for f in (f"runs/{tag}.jsonl", f"runs/noacc_{tag}.jsonl"):
        for l in open(f"{D}/{f}"):
            o = json.loads(l); m = meta[o["id"]]
            lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]; z = sum(math.exp(v) for v in lp) or 1.0
            P[(m["item"], m["src"], m["valence"])] += math.exp(lp[m["perm"].index(m["target"])]) / z / 2
    items = sorted({k[0] for k in P if k[1] == "other_noacc"})
    s = {src: [P[(i, src, "pos")] - P[(i, src, "neg")] for i in items] for src in ("self", "other", "other_noacc")}
    rng = random.Random(0); bs = defaultdict(list)
    for _ in range(1000):
        idx = [rng.randrange(len(items)) for _ in items]; b = sum(s["self"][i] for i in idx)
        for k in ("other", "other_noacc"):
            bs[k].append(sum(s[k][i] for i in idx) / b)
        bs["diff"].append((sum(s["other_noacc"][i] for i in idx) - sum(s["other"][i] for i in idx)) / len(idx))
    mu = {k: sum(v) / len(v) for k, v in s.items()}
    q = {k: sorted(v) for k, v in bs.items()}
    print(f"{tag:12s} self {mu['self']:+.3f}  other(no sentence) {mu['other_noacc']:+.3f}  other(with sentence) {mu['other']:+.3f}  |  "
          f"ratio no-sentence {mu['other_noacc']/mu['self']:.2f} [{q['other_noacc'][25]:.2f},{q['other_noacc'][974]:.2f}]  "
          f"with {mu['other']/mu['self']:.2f} [{q['other'][25]:.2f},{q['other'][974]:.2f}]  "
          f"abs reduction {mu['other_noacc']-mu['other']:+.3f} [{q['diff'][25]:+.3f},{q['diff'][974]:+.3f}]")
