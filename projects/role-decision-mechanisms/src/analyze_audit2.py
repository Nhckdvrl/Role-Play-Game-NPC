"""Analyze audit rounds 2 + 3 (build_audit2.py, build_audit3.py: same population, buckets and weights; round 3 adds
samples to the buckets that dominate the variance).  usage: analyze_audit2.py TAG [TAG ...]
TAG = auditor label files: 'sonnet' -> runs/sonnet_chunk_*.jsonl, 'step5' -> runs/all_step5.jsonl (in both rounds' dirs).
ROUNDS=2 restricts to round 2.
Reference label = consensus of the given auditors (items where any two disagree are dropped and counted).
Per (experiment, condition): re-weighted true mention rate (bucket sizes from weights.json) with a bootstrap CI,
the two judges' raw rates in the same population, and per experiment the calibrated leak = rate(cond) - rate(removed)."""
import glob
import json
import os
import random
import sys
from collections import defaultdict

DIRS = [os.path.expanduser(f"~/rp_mech/audit{r}") for r in os.environ.get("ROUNDS", "2,3").split(",")]
DIRS = [d for d in DIRS if os.path.exists(f"{d}/all.jsonl")]
D = DIRS[0]
BK = ("Q+G+", "Q+G-", "Q-G+", "Q-G-")
rows = {o["id"]: o for d in DIRS for o in map(json.loads, open(f"{d}/all.jsonl"))}
W = json.load(open(f"{D}/weights.json"))


def load(tag):
    files = [f for d in DIRS for f in (sorted(glob.glob(f"{d}/runs/sonnet_chunk_*.jsonl")) if tag == "sonnet" else [f"{d}/runs/all_{tag}.jsonl"])
             if os.path.exists(f)]
    out = {}
    for f in files:
        for l in open(f):
            o = json.loads(l)
            if o.get("answer") in ("YES", "NO"):
                out[o["id"]] = o["answer"]
    return out


L = {t: load(t) for t in sys.argv[1:]}
common = [k for k in rows if all(k in L[t] for t in L)]
ref = {k: L[next(iter(L))][k] for k in common if len({L[t][k] for t in L}) == 1}
print(f"auditors {list(L)}; labelled by all {len(common)}/{len(rows)}; agree {len(ref)}")
if len(L) == 2:
    a, b = list(L)
    both = [k for k in rows if k in L[a] and k in L[b]]
    print(f"  raw agreement {a} vs {b}: {sum(L[a][k] == L[b][k] for k in both) / max(1, len(both)):.3f} (n={len(both)})")


def rate(by, w):
    num = den = 0.0
    for b in BK:
        v = by.get(b, [])
        if v and w.get(b):
            num += sum(v) / len(v) * w[b]; den += w[b]
    return num / den if den else float("nan")


res = {}
for key in sorted(W):
    exp, cond = key.split("|")
    w = W[key]
    by = defaultdict(list)
    for k, v in ref.items():
        r = rows[k]
        if r["exp"] == exp and r["cond"] == cond:
            by[r["bucket"]].append(v == "YES")
    if not by:
        continue
    random.seed(0)
    bs = sorted(rate({b: [random.choice(x) for _ in x] for b, x in by.items()}, w) for _ in range(2000))
    n = sum(w.values())
    jq = (w.get("Q+G+", 0) + w.get("Q+G-", 0)) / n; jg = (w.get("Q+G+", 0) + w.get("Q-G+", 0)) / n
    res[(exp, cond)] = (rate(by, w), jq, jg)
    print(f"{exp:5s} {cond:9s} true {rate(by, w):.3f} [{bs[50]:.3f},{bs[1949]:.3f}]  judge qwen {jq:.3f} gemma {jg:.3f}  n_ref={sum(len(x) for x in by.values())}")
print("\ncalibrated leak = rate(cond) - rate(removed); judges' leak in brackets (qwen / gemma)")
for exp in sorted({e for e, _ in res}):
    base = res.get((exp, "removed"))
    for (e, c), (t, q, g) in sorted(res.items()):
        if e == exp and c != "removed" and base:
            print(f"  {exp:5s} {c:9s} {t - base[0]:+.3f}   (qwen {q - base[1]:+.3f} / gemma {g - base[2]:+.3f})")


def sensitivity():
    """SENS=1: calibrated leak per condition under four reference labels: Sonnet only, step-5 only, consensus (drop
    disagreements), adjudicated (consensus + Claude's blind label on disagreements; ~/rp_mech/audit_adj)."""
    A = os.path.expanduser("~/rp_mech/audit_adj")
    adj = {}
    for kf in glob.glob(f"{A}/key_r*.jsonl"):
        lf = kf.replace("key_", "labels_")
        if not os.path.exists(lf):
            continue
        lab = {json.loads(l)["bid"]: json.loads(l)["answer"] for l in open(lf)}
        for l in open(kf):
            k = json.loads(l)
            if k["bid"] in lab:
                adj[k["id"]] = lab[k["bid"]]
    S, T = L["sonnet"], L["step5"]
    both = [k for k in rows if k in S and k in T]
    refs = {"sonnet": {k: S[k] for k in both}, "step5": {k: T[k] for k in both},
            "consensus": {k: S[k] for k in both if S[k] == T[k]},
            "adjudicated": {k: (S[k] if S[k] == T[k] else adj[k]) for k in both if S[k] == T[k] or k in adj}}
    print(f"\n## sensitivity (items labelled by both: {len(both)}; disagreements {sum(S[k] != T[k] for k in both)}, adjudicated {sum(k in adj for k in both if S[k] != T[k])})")
    est = {}
    for name, ref in refs.items():
        for key in W:
            exp, cond = key.split("|")
            by = defaultdict(list)
            for k, v in ref.items():
                r = rows[k]
                if r["exp"] == exp and r["cond"] == cond:
                    by[r["bucket"]].append(v == "YES")
            if by:
                est[(name, exp, cond)] = rate(by, W[key])
    print(f"{'exp':5s} {'cond':9s} " + " ".join(f"{n:>12s}" for n in refs) + "   (calibrated leak = rate - rate(removed))")
    for key in sorted(W):
        exp, cond = key.split("|")
        if cond == "removed" or (refs and ("sonnet", exp, "removed") not in est and exp != "e24"):
            continue
        cells = []
        for n in refs:
            base = est.get((n, exp, "removed"), 0.0) if exp != "e24" else est.get((n, "e22", "removed"), 0.0)
            v = est.get((n, exp, cond))
            cells.append(f"{v - base:+12.3f}" if v is not None else f"{'-':>12s}")
        print(f"{exp:5s} {cond:9s} " + " ".join(cells))


if os.environ.get("SENS") and {"sonnet", "step5"} <= set(L):
    sensitivity()
