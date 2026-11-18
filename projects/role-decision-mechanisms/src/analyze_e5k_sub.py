"""E5k on a story subset: sens (self/other/world) for the unfiltered rebuild (e5g0, restricted to the same stories)
and for each available filtered run, plus per-passage-K flag statistics.
usage: analyze_e5k_sub.py TAG RUN_SUFFIX [RUN_SUFFIX ...]   e.g. llama31_8b e5k_llama31_8b_q e5k_llama31_8b"""
import json, math, os, random, sys
from collections import defaultdict
D = "/home/xiang/rp_mech/lc_valence"
meta = {}
for l in open(f"{D}/prompts.jsonl"):
    r = json.loads(l); r.pop("messages"); meta[r["id"]] = r
tag, runs = sys.argv[1], sys.argv[2:]
def load(name):
    P = defaultdict(float)
    for l in open(f"{D}/e5g/{name}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]; z = sum(math.exp(v) for v in lp) or 1.0
        P[(m["item"], m["src"], m["valence"])] += math.exp(lp[m["perm"].index(m["target"])]) / z / 2
    return P
Ps = {r: load(r) for r in runs if os.path.exists(f"{D}/e5g/{r}.jsonl")}
items = sorted(set.intersection(*[{k[0] for k in P} for P in Ps.values()]))
Ps = {"e5g0_" + tag: load("e5g0_" + tag), **Ps}
print(f"=== {tag}: {len(items)} common stories")
for name, P in Ps.items():
    s = {src: [P[(i, src, "pos")] - P[(i, src, "neg")] for i in items] for src in ("self", "other", "world")}
    mu = {k: sum(v) / len(v) for k, v in s.items()}
    print(f"{name:24s} self {mu['self']:+.3f} other {mu['other']:+.3f} world {mu['world']:+.3f} | other/self {mu['other']/mu['self']:.2f} world/self {mu['world']/mu['self']:.2f}")
    if name.startswith("e5l_") and os.path.exists(f"{D}/e5g/{name.replace('e5l_', 'e5l_flags_')}.jsonl"):
        loc = defaultdict(list); dropp = defaultdict(list); dropo = defaultdict(list)
        for l in open(f"{D}/e5g/{name.replace('e5l_', 'e5l_flags_')}.jsonl"):
            f = json.loads(l)
            if f["item"] not in items:
                continue
            located = f["precedent_index"] in f["top"]
            loc[f["src"]].append(located)
            dropp[f["src"]].append(located and f["pyes"][f["top"].index(f["precedent_index"])] < 0.5)
            dropo[f["src"]].append(sum(1 for i, p in zip(f["top"], f["pyes"]) if i != f["precedent_index"] and p < 0.5))
        print("    precedent located in top-k: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(loc.items())) +
              " | precedent deleted: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(dropp.items())) +
              " | other passages deleted per story: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(dropo.items())))
    fl = f"{D}/e5g/{name.replace('e5k_', 'e5k_flags_')}.jsonl"
    if name.startswith("e5k_") and os.path.exists(fl):
        b = defaultdict(list); sh = defaultdict(list)
        for l in open(fl):
            f = json.loads(l)
            if f["item"] not in items:
                continue
            b[f["src"]].append(f["pyes"][f["precedent_index"]] < 0.5)
            sh[f["src"]].append(sum(1 for i, p in enumerate(f["pyes"]) if i != f["precedent_index"] and p < 0.5) / max(1, f["n_passages"] - 1))
        print("    precedent judged unknown: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(b.items())) +
              " | memory passages removed: " + "  ".join(f"{k} {sum(v)/len(v):.2f}" for k, v in sorted(sh.items())))
