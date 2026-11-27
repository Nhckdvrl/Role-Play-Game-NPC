"""Analyze mechanism study A (build_knp_addr.py; MECH_A_PROTOCOL.md sections 3, 4 and 9).
usage: analyze_knp_addr.py TAG [TAG ...]      (runs in ~/rp_mech/knp_addr/runs/addr_TAG_{knp,stom}.jsonl)
Per model x dataset x query:
  D: R(v) = 1 - leak(v)/leak(orig), leak(v) = P(knowledge action | v, q) - floor.  Primary floor = P(removed, D-none) of the
     same mode (section 9.4); secondary floor = the query's own removed (FLOOR=own).
  K: R(v) = (K(orig) - K(v)) / K(orig), K = P(yes, knows).
  G = R(post) - R(pre) (position gap), C = R(post) - R(postre) (cost of a later unqualified mention), rep = leak(origre)/leak(orig),
  Cr = R(post) - [1 - leak(postre)/leak(origre)]: the cost after removing what repeating S does by itself (section 9.2 control).
95% CIs by bootstrap over stories (B=1000).  Then the pre-registered decision table (section 4) per model x dataset x
qualifier type x mode, and a count across the four families."""
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

D = os.path.expanduser("~/rp_mech/knp_addr")
FLOOR = os.environ.get("FLOOR", "dnone")
VERS = ("orig", "removed", "origre", "acc_pre", "acc_post", "acc_postre", "lab_pre", "lab_post", "lab_postre")
FAM4 = ("qwen3_8b", "llama31_8b", "gemma3_12b", "mistral24b")
B = 1000

meta = {}
for l in open(f"{D}/addr.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o


def load(tag):
    acc = defaultdict(list)
    for l in (l for part in ("knp", "stom") if os.path.exists(f"{D}/runs/addr_{tag}_{part}.jsonl")
              for l in open(f"{D}/runs/addr_{tag}_{part}.jsonl")):
        o = json.loads(l); m = meta[o["id"]]
        if "answer" in o:  # API run (api_knp_access.py with PROMPTS=addr_api.jsonl): parsed letter, one order per cell
            if o["answer"] is None:
                continue
            acc[(m["ds"], m["item"], m["ver"], m["q"])].append(float(o["answer"] == m["pos_letter"]))
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["ds"], m["item"], m["ver"], m["q"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = defaultdict(dict)  # ds -> {(item, ver, q): p}
    for (ds, it, v, q), x in acc.items():
        P[ds][(it, v, q)] = sum(x) / len(x)
    return P


def stats(M, items, qs):
    """M: dict (item, ver, q) -> p.  Returns arrays A[q] of shape (n_items, n_vers)."""
    return {q: np.array([[M.get((i, v, q), np.nan) for v in VERS] for i in items]) for q in qs}


def summarize(A, idx, q):
    """Statistics for one query from per-item matrices (rows idx).  Returns dict of scalars."""
    V = {v: k for k, v in enumerate(VERS)}
    m = {v: np.nanmean(A[q][idx, V[v]]) for v in VERS}
    out = {}
    if q.startswith("K"):
        R = lambda v: (m["orig"] - m[v]) / m["orig"]
        out["base"] = m["orig"]
    else:
        mode = q.split("-")[0]
        fl = np.nanmean(A[f"{mode}-none"][idx, V["removed"]]) if FLOOR == "dnone" else m["removed"]
        lk = lambda v: m[v] - fl
        R = lambda v: 1 - lk(v) / lk("orig")
        out["base"] = lk("orig"); out["rep"] = lk("origre") / lk("orig")
    for t in ("acc", "lab"):
        for p in ("pre", "post", "postre"):
            out[f"{t}_{p}"] = R(f"{t}_{p}")
        out[f"{t}_G"] = out[f"{t}_post"] - out[f"{t}_pre"]
        out[f"{t}_C"] = out[f"{t}_post"] - out[f"{t}_postre"]
        # repetition-corrected cost (section 9.2 control): post+remention judged against orig+remention, not orig
        out[f"{t}_Cr"] = out[f"{t}_C"] if q.startswith("K") else out[f"{t}_post"] - (1 - lk(f"{t}_postre") / lk("origre"))
    return out


def main():
    rng = np.random.default_rng(0)
    verdict = defaultdict(lambda: defaultdict(list))  # (ds, t, mode) -> hypothesis -> [tags]
    for tag in sys.argv[1:]:
        P = load(tag)
        for ds in ("knp", "stom"):
            if ds not in P:
                continue
            M = P[ds]
            items = sorted({k[0] for k in M})
            qs = sorted({k[2] for k in M})
            A = stats(M, items, qs)
            n = len(items)
            point = {q: summarize(A, np.arange(n), q) for q in qs}
            boot = {q: [] for q in qs}
            for _ in range(B):
                idx = rng.integers(0, n, n)
                for q in qs:
                    boot[q].append(summarize(A, idx, q))
            ci = lambda q, k: tuple(np.percentile([b[k] for b in boot[q]], [2.5, 97.5]))
            print(f"\n## {tag}  {ds}  (n={n} stories, floor={FLOOR})")
            print(f"{'query':10s} {'base':>6s} {'rep':>5s} | " + " | ".join(f"{t}: pre  post  p+re   G [95% CI]          C [95% CI]" for t in ("acc", "lab")))
            for q in qs:
                s = point[q]
                row = f"{q:10s} {s['base']:6.3f} {s.get('rep', float('nan')):5.2f} | "
                row += " | ".join(f"{t}: {s[t + '_pre']:4.2f} {s[t + '_post']:5.2f} {s[t + '_postre']:5.2f}  {s[t + '_G']:+.2f} [{ci(q, t + '_G')[0]:+.2f},{ci(q, t + '_G')[1]:+.2f}]  "
                                  f"{s[t + '_C']:+.2f} [{ci(q, t + '_C')[0]:+.2f},{ci(q, t + '_C')[1]:+.2f}]" for t in ("acc", "lab"))
                print(row + "   Cr " + " / ".join(f"{t}: {s[t + '_Cr']:+.2f} [{ci(q, t + '_Cr')[0]:+.2f},{ci(q, t + '_Cr')[1]:+.2f}]" for t in ("acc", "lab")))
            # pre-registered decision table (section 4)
            modes = sorted({q.split("-")[0] for q in qs if q.startswith("D")})
            diff = lambda q1, q2, k: np.percentile([a[k] - b[k] for a, b in zip(boot[q1], boot[q2])], [2.5, 97.5])
            for mode in modes:
                for t in ("acc", "lab"):
                    g = lambda a: point[f"{mode}-{a}"][f"{t}_G"]
                    gk = lambda a: point[f"K-{a}"][f"{t}_G"]
                    kr_gt_kv = diff("K-ref", "K-verb", f"{t}_G")[0] > 0
                    h_addr = g("verb") <= 0.5 * g("none") and g("ref") <= 0.5 * g("none") and kr_gt_kv
                    c_big = point[f"{mode}-none"][f"{t}_C"] >= 0.5 * point[f"{mode}-none"][f"{t}_post"]
                    verb_lower = diff(f"{mode}-none", f"{mode}-verb", f"{t}_post")[0] > 0  # R(none,post) - R(verb,post) > 0
                    h_recent = c_big and verb_lower
                    both = c_big and not verb_lower
                    lo_dv = ci(f"{mode}-verb", f"{t}_G")[0]; hi_kv = ci("K-verb", f"{t}_G")[1]
                    h_route = g("verb") > 2 * gk("verb") and lo_dv > hi_kv
                    flags = [h for h, ok in (("H-addr", h_addr), ("H-recent", h_recent), ("both(content+address)", both), ("H-route", h_route)) if ok] or ["none"]
                    print(f"  decision table {mode} {t}: G(none/ref/verb) {g('none'):+.2f}/{g('ref'):+.2f}/{g('verb'):+.2f}  G(K-ref/K-verb) {gk('ref'):+.2f}/{gk('verb'):+.2f}"
                          f"  C(none) {point[f'{mode}-none'][f'{t}_C']:+.2f} vs R(post) {point[f'{mode}-none'][f'{t}_post']:.2f}  -> {', '.join(flags)}")
                    for h in flags:
                        verdict[(ds, t, mode)][h].append(tag)
    print("\n## verdict counts (four families:", ", ".join(FAM4) + ")")
    for key, d in sorted(verdict.items()):
        print(f"  {key}: " + "; ".join(f"{h} {sum(x in FAM4 for x in v)}/4 {v}" for h, v in sorted(d.items())))


if __name__ == "__main__":
    main()
