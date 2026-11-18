"""Analyze E9 (build_simpletom_len.py). usage: analyze_simpletom_len.py OUT_DIR TAG [TAG ...]
Per config x template: P(naive) under D / D_kfact / D_del, removal gap, and the fraction of the gap the access fact
recovers (ratio of means, bootstrap CI over stories), split also by filler pool."""
import json
import math
import random
import sys
from collections import defaultdict

out = sys.argv[1]
meta = {}
for l in open(f"{out}/len.jsonl"):
    o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
CFG = ["L0", "mid400", "mid1600", "pre1600"]


def boot(rows, B=1000):
    random.seed(0); n = len(rows); vals = []
    for _ in range(B):
        s = [rows[random.randrange(n)] for _ in range(n)]
        d = sum(r[0] for r in s); k = sum(r[1] for r in s); e = sum(r[2] for r in s)
        vals.append((k - d) / (e - d) if e - d > 1e-6 else float("nan"))
    vals.sort(); return vals[int(.025 * B)], vals[int(.975 * B)]


import os
for fn in ("len_b.jsonl", "len_c.jsonl"):
    for l in open(f"{out}/{fn}") if os.path.exists(f"{out}/{fn}") else []:
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o

for tag in sys.argv[2:]:
    P = defaultdict(list)
    files = [f"{out}/runs/{p}_{tag}.jsonl" for p in ("len", "lenb", "lenc", "lenac") if os.path.exists(f"{out}/runs/{p}_{tag}.jsonl")]
    for l in (x for f in files for x in open(f)):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        P[(m["story_id"], m["cfg"], m["kind"], m["tpl"])].append((pa if m["good_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    P = {k: sum(v) / len(v) for k, v in P.items()}
    pool = {m["story_id"]: m["pool"] for m in meta.values()}
    sids = sorted({k[0] for k in P})
    print(f"## {tag}  ({len(sids)} stories)")
    for tpl in ("T1", "T2"):
        for cfg in CFG:
            for pl in ("all", "A", "B"):
                rows = [(P[(s, cfg, "D", tpl)], P[(s, cfg, "D_kfact", tpl)], P[(s, cfg, "D_del", tpl)]) for s in sids
                        if (s, cfg, "D", tpl) in P and (pl == "all" or pool[s] == pl)]
                if not rows:
                    continue
                d, k, e = (sum(r[i] for r in rows) / len(rows) for i in range(3))
                rec = (k - d) / (e - d) if e - d > 1e-6 else float("nan")
                lo, hi = boot(rows) if pl == "all" else (float("nan"), float("nan"))
                tail = f"[{lo:.2f},{hi:.2f}]" if pl == "all" else ""
                print(f"  {tpl} {cfg:8s} pool {pl:3s} n={len(rows):4d}  P(naive): D {d:.3f}  D_kfact {k:.3f}  D_del {e:.3f}  gap {e - d:+.3f}  recovery {rec:.2f} {tail}")
    if any(k[2] == "D_del_kfact" for k in P):
        print("  cue vs filtering (pool all): cue = P(naive|del+fact) - P(naive|del); leak plain = del - D; leak with fact on both sides = del+fact - D+fact")
        for tpl in ("T1", "T2"):
            for cfg in CFG:
                ks = [s_ for s_ in sids if (s_, cfg, "D_del_kfact", tpl) in P and (s_, cfg, "D", tpl) in P]
                if not ks:
                    continue
                m = lambda kind: sum(P[(s_, cfg, kind, tpl)] for s_ in ks) / len(ks)
                print(f"  {tpl} {cfg:8s} n={len(ks):4d}  cue {m('D_del_kfact') - m('D_del'):+.3f}   leak plain {m('D_del') - m('D'):+.3f}   "
                      f"leak with fact {m('D_del_kfact') - m('D_kfact'):+.3f}   (suppression share {1 - (m('D_del_kfact') - m('D_kfact')) / max(m('D_del') - m('D'), 1e-6):.2f})")
    if any(k[2] == "D_irr" for k in P):
        print("  generic cue vs specific (pool all): generic = P(naive|irr) - P(naive|D); specific recovery = (kfact - irr) / (del - D)")
        for tpl in ("T1", "T2"):
            for cfg in CFG:
                ks = [s_ for s_ in sids if (s_, cfg, "D_irr", tpl) in P and (s_, cfg, "D", tpl) in P]
                if not ks:
                    continue
                m = lambda kind: sum(P[(s_, cfg, kind, tpl)] for s_ in ks) / len(ks)
                gap = m("D_del") - m("D")
                print(f"  {tpl} {cfg:8s} n={len(ks):4d}  D {m('D'):.3f}  irr {m('D_irr'):.3f}  kfact {m('D_kfact'):.3f}  del {m('D_del'):.3f}   "
                      f"generic recovery {(m('D_irr') - m('D')) / gap:.2f}   specific recovery {(m('D_kfact') - m('D_irr')) / gap:.2f}")
    print()
