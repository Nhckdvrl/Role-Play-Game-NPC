"""Analyze E7b (build_novel_qform.py). usage: analyze_novel_qform.py TAG [TAG ...]
sens(src) = mean over items of P(X | pos) - P(X | neg); ratios other/self and world/self with bootstrap CIs over items.
Forms: yn_do, yn_think (2 paraphrases each, here), E5c's qualified conclusion question (yn_think_qual, if present),
abcd_think (2 paraphrases, here), abcd_do (the E5 decision run)."""
import json
import math
import os
import random
import sys
from collections import defaultdict

Q = "/home/xiang/rp_mech/novel_qform"
V = "/home/xiang/rp_mech/lc_valence"


def meta_of(path):
    m = {}
    for l in open(path):
        o = json.loads(l); o.pop("messages", None); m[o["id"]] = o
    return m


def yn(run, meta, keyf):
    acc = defaultdict(list)
    for l in open(run):
        o = json.loads(l); m = meta.get(o["id"])
        if m is None:
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[keyf(m) + (m["item"], m["src"], m["valence"])].append((pa if m["yes_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    return {k: sum(v) / len(v) for k, v in acc.items()}


def abcd(run, meta, keyf):
    acc = defaultdict(list)
    for l in open(run):
        o = json.loads(l); m = meta.get(o["id"])
        if m is None:
            continue
        lp = [max(o[f"lp{x}"], -50) for x in "ABCD"]; z = sum(math.exp(v) for v in lp) or 1.0
        acc[keyf(m) + (m["item"], m["src"], m["valence"])].append(math.exp(lp[m["perm"].index(m["target"])]) / z)
    return {k: sum(v) / len(v) for k, v in acc.items()}


def report(name, P):
    items = sorted({k[-3] for k in P})
    s = {src: [P[(name, i, src, "pos")] - P[(name, i, src, "neg")] for i in items if (name, i, src, "pos") in P and (name, i, src, "neg") in P]
         for src in ("self", "other", "world")}
    n = len(s["self"])
    if n == 0:
        return
    random.seed(0); B = 1000; ro, rw = [], []
    for _ in range(B):
        idx = [random.randrange(n) for _ in range(n)]
        se = sum(s["self"][j] for j in idx)
        ro.append(sum(s["other"][j] for j in idx) / se if se else float("nan")); rw.append(sum(s["world"][j] for j in idx) / se if se else float("nan"))
    ro.sort(); rw.sort()
    m = {k: sum(v) / len(v) for k, v in s.items()}
    print(f"  {name:16s} n={n:3d}  sens self {m['self']:+.3f}  other {m['other']:+.3f}  world {m['world']:+.3f}   "
          f"other/self {m['other'] / m['self']:.2f} [{ro[25]:.2f},{ro[975]:.2f}]  world/self {m['world'] / m['self']:.2f} [{rw[25]:.2f},{rw[975]:.2f}]")


for tag in sys.argv[1:]:
    print(f"## {tag}")
    P = {}
    if os.path.exists(f"{Q}/runs/yn_{tag}.jsonl"):
        my = meta_of(f"{Q}/yn.jsonl")
        P.update(yn(f"{Q}/runs/yn_{tag}.jsonl", my, lambda m: (f"{m['form']}/{m['para']}",)))
        P.update(yn(f"{Q}/runs/yn_{tag}.jsonl", my, lambda m: (f"{m['form']}/pooled",)))
    if os.path.exists(f"{V}/runs/conclk_{tag}.jsonl"):
        P.update(yn(f"{V}/runs/conclk_{tag}.jsonl", meta_of(f"{V}/concl_k.jsonl"), lambda m: ("yn_think_qual",)))
    if os.path.exists(f"{Q}/runs/abcd_{tag}.jsonl"):
        ma = meta_of(f"{Q}/abcd.jsonl")
        P.update(abcd(f"{Q}/runs/abcd_{tag}.jsonl", ma, lambda m: (f"abcd_think/{m['para']}",)))
        P.update(abcd(f"{Q}/runs/abcd_{tag}.jsonl", ma, lambda m: ("abcd_think/pooled",)))
    if os.path.exists(f"{V}/runs/{tag}.jsonl"):
        P.update(abcd(f"{V}/runs/{tag}.jsonl", meta_of(f"{V}/prompts.jsonl"), lambda m: ("abcd_do",)))
    for name in ("abcd_do", "abcd_think/0", "abcd_think/1", "abcd_think/pooled", "yn_do/0", "yn_do/1", "yn_do/pooled",
                 "yn_think/0", "yn_think/1", "yn_think/pooled", "yn_think_qual"):
        report(name, P)
    print()
