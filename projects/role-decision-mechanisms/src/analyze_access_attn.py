"""Analyze E16 (mech_access_attn.py). usage: analyze_access_attn.py TAG [TAG ...]
Per question type (K / decision): (1) effect of the access clause = P(never) vs P(saw); (2) causal effect of knocking
out the clause = mean |P - P_knock| per version; (3) attention mass from the final position to the clause and to the
key sentence, summed over layers and split into thirds of depth, normalised by clause length."""
import json
import sys
from collections import defaultdict

for tag in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f"/home/xiang/rp_mech/knp_attn/attn_{tag}.jsonl")]
    g = defaultdict(list)
    for r in rows:
        g[(r["q"], r["ver"])].append(r)
    print(f"## {tag}  ({len(rows) // 4} stories)")
    for q in ("K", "D"):
        pn = sum(r["p"] for r in g[(q, "never")]) / len(g[(q, "never")]); ps = sum(r["p"] for r in g[(q, "saw")]) / len(g[(q, "saw")])
        ko = [abs(r["p"] - r["p_knock"]) for r in g[(q, "never")] + g[(q, "saw")] if r["p_knock"] is not None]
        L = len(rows[0]["clause"]); thirds = [range(0, L // 3), range(L // 3, 2 * L // 3), range(2 * L // 3, L)]
        cl = [sum(sum(r["clause"][i] for i in t) / len(t) for r in g[(q, "never")] + g[(q, "saw")]) / (len(g[(q, "never")]) * 2) for t in thirds]
        ky = [sum(sum(r["key"][i] for i in t) / len(t) for r in g[(q, "never")] + g[(q, "saw")]) / (len(g[(q, "never")]) * 2) for t in thirds]
        name = "K       " if q == "K" else "decision"
        print(f"  {name} P(never) {pn:.3f}  P(saw) {ps:.3f}  clause effect {ps - pn:+.3f}   knockout |dP| {sum(ko) / len(ko) if ko else float('nan'):.3f}   "
              f"attn to clause (early/mid/late layers) {cl[0]:.4f} {cl[1]:.4f} {cl[2]:.4f}   to key {ky[0]:.4f} {ky[1]:.4f} {ky[2]:.4f}")
    print()
