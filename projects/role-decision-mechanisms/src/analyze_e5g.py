"""E5g analysis: valence-contrast sens (self/other/world) on the rebuilt-unfiltered (e5g0) vs model-filtered (e5g)
prompts, plus how often the model flagged the injected precedent and what share of memory passages it removed.
usage: analyze_e5g.py TAG [...]"""
import json, math, random, sys
from collections import defaultdict
D = "/home/xiang/rp_mech/lc_valence"
meta = {}
for l in open(f"{D}/prompts.jsonl"):
    r = json.loads(l); r.pop("messages"); meta[r["id"]] = r
for tag in sys.argv[1:]:
    out = []
    for run in ("e5g0", "e5g", "e5h", "e5k"):
        import os
        if not os.path.exists(f"{D}/e5g/{run}_{tag}.jsonl"):
            continue
        P = defaultdict(float)
        for l in open(f"{D}/e5g/{run}_{tag}.jsonl"):
            o = json.loads(l); m = meta[o["id"]]
            lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]; z = sum(math.exp(v) for v in lp) or 1.0
            P[(m["item"], m["src"], m["valence"])] += math.exp(lp[m["perm"].index(m["target"])]) / z / 2
        items = sorted({k[0] for k in P})
        s = {src: [P[(i, src, "pos")] - P[(i, src, "neg")] for i in items] for src in ("self", "other", "world")}
        mu = {k: sum(v) / len(v) for k, v in s.items()}
        rng = random.Random(0); rat = defaultdict(list)
        for _ in range(1000):
            idx = [rng.randrange(len(items)) for _ in items]; b = sum(s["self"][i] for i in idx)
            for k in ("other", "world"):
                rat[k].append(sum(s[k][i] for i in idx) / b)
        q = {k: sorted(v) for k, v in rat.items()}
        out.append(f"{run:5s} self {mu['self']:+.3f} other {mu['other']:+.3f} world {mu['world']:+.3f} | other/self "
                   f"{mu['other']/mu['self']:.2f} [{q['other'][25]:.2f},{q['other'][974]:.2f}] world/self {mu['world']/mu['self']:.2f} "
                   f"[{q['world'][25]:.2f},{q['world'][974]:.2f}]")
    fl = [json.loads(l) for l in open(f"{D}/e5g/e5g_flags_{tag}.jsonl")]
    by = defaultdict(list); share = defaultdict(list)
    for f in fl:
        by[f["src"]].append(bool(f["precedent_flagged"])); share[f["src"]].append(len([i for i in f["flagged"] if i != f["precedent_index"]]) / max(1, f["n_passages"] - 1))
    print(f"=== {tag}"); print("\n".join(out))
    for fv in ("e5h", "e5k"):
      if os.path.exists(f"{D}/e5g/{fv}_flags_{tag}.jsonl"):
        fh = [json.loads(l) for l in open(f"{D}/e5g/{fv}_flags_{tag}.jsonl")]
        b2 = defaultdict(list); s2 = defaultdict(list)
        for f in fh:
            b2[f["src"]].append(f["pyes"][f["precedent_index"]] < 0.5)
            s2[f["src"]].append(sum(1 for i, p in enumerate(f["pyes"]) if i != f["precedent_index"] and p < 0.5) / max(1, f["n_passages"] - 1))
        print(f"  [{fv} per-passage K] precedent judged unknown: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(b2.items())) +
              " | other memory passages removed: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(s2.items())))
    print("  precedent flagged: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(by.items())) +
          " | other memory passages removed: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(share.items())))
