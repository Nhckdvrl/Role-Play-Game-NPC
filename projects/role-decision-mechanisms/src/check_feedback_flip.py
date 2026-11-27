# Selectivity on MV dev flip pairs, broken down by flip direction, with story-cluster bootstrap CIs.
# Also the clean-view reference (base model on the views of the two versions).
import json, math, os, random
from collections import defaultdict
R = os.path.expanduser("~/rp_mech/method/dev/runs"); F = os.path.expanduser("~/rp_mech/mv/flip/flips.jsonl")
pairs = [r for r in map(json.loads, open(F)) if r["split"] == "dev"]
def load(path, rename=None):
    acc = defaultdict(list)
    for l in open(path):
        o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|")
        if rename: v = rename.get(v, v)
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    return {k: sum(x) / len(x) for k, x in acc.items()}
def direction(r):
    o, t = r["orig_route"], r["target_route"]
    if r["correct"] == "with":  # original was a not-know route, flipped to knowing
        return f"natural-unknown({o})->{t}"
    return f"{o}->explicit-absent"
groups = defaultdict(list)
for r in pairs: groups[direction(r)].append(r)
def sel(P, rows, a="full", b="flipfull", mode="P"):
    out = []
    for r in rows:
        k0, k1 = (r["story"], r["pid"], a, mode), (r["story"], r["pid"], b, mode)
        if k0 in P and k1 in P:
            kn, un = (k1, k0) if r["correct"] == "with" else (k0, k1)
            out.append((r["story"], P[kn] - P[un]))
    return out
def ci(vals, B=2000):
    if not vals: return float("nan"), float("nan"), float("nan"), 0
    by = defaultdict(list)
    for s, d in vals: by[s].append(d)
    ss = list(by); m = sum(d for _, d in vals) / len(vals); bs = []
    rng = random.Random(0)
    for _ in range(B):
        smp = [d for s in (rng.choice(ss) for _ in ss) for d in by[s]]
        bs.append(sum(smp) / len(smp))
    bs.sort(); return m, bs[int(.025 * B)], bs[int(.975 * B)], len(vals)
models = {"base": (f"{R}/hfbase_qwen3_8b.jsonl", f"{R}/flipeval_base_qwen3_8b.jsonl", None)}
for n in ("v2full", "flipab", "pair05", "pair2", "pair2hi"):
    models[n] = (f"{R}/cpsd_{n}_qwen3_8b.jsonl", f"{R}/flipeval_cpsd_{n}_qwen3_8b.jsonl", {f"cpsd_{n}": "full", f"cpsd_{n}_view": "view"})
print("groups:", {g: len(v) for g, v in sorted(groups.items())})
for mode in ("P", "EU"):
    print(f"\n=== mode {mode}: selectivity mean [95% story-bootstrap CI] (n)")
    for name, (a, b, ren) in models.items():
        P = load(a, ren); P.update(load(b))
        line = [f"ALL {ci(sel(P, pairs, mode=mode))[0]:+.3f} [{ci(sel(P, pairs, mode=mode))[1]:+.3f},{ci(sel(P, pairs, mode=mode))[2]:+.3f}]"]
        if name == "base":
            m = ci(sel(P, pairs, "view", "flipview", mode)); line.append(f"clean-view ref {m[0]:+.3f} [{m[1]:+.3f},{m[2]:+.3f}]")
        print(f"## {name}: " + "  ".join(line))
        for g, rows in sorted(groups.items()):
            m = ci(sel(P, rows, mode=mode)); s = f"   {g:42s} {m[0]:+.3f} [{m[1]:+.3f},{m[2]:+.3f}] n={m[3]}"
            if name == "base":
                v = ci(sel(P, rows, "view", "flipview", mode)); s += f"   | clean-view ref {v[0]:+.3f}"
            print(s)
