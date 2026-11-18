"""E6c: conclusion bridge on KNP. Causal leak (full - removed) for: plain decision (E6), conclusion K itself, and the
bridged decision. usage: analyze_knp_concl.py TAG [...]"""
import json, math, os, random, sys
from collections import defaultdict
D = "/home/xiang/rp_mech/knp"
def ci(xs):
    rng = random.Random(0); n = len(xs); m = sum(xs) / n
    b = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(1000))
    return f"{m:+.3f} [{b[25]:+.3f},{b[974]:+.3f}]"
def load_dec(path, meta):
    P = defaultdict(list)
    for l in open(path):
        o = json.loads(l); m = meta.get(o["id"])
        if m is None: continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        if pa + pb: P[(m["item"], m["cond"], m["mode"])].append((pa if m["with_letter"] == "A" else pb) / (pa + pb))
    return {k: sum(v) / len(v) for k, v in P.items()}
for tag in sys.argv[1:]:
    meta = {}
    for pf in (f"{D}/dec.jsonl", f"{D}/concl_{tag}.jsonl"):
        if os.path.exists(pf):
            for l in open(pf):
                r = json.loads(l); r.pop("messages"); meta[r["id"]] = r
    P = load_dec(f"{D}/runs/dec_{tag}.jsonl", meta)
    if os.path.exists(f"{D}/runs/concl_{tag}.jsonl"):
        P.update(load_dec(f"{D}/runs/concl_{tag}.jsonl", meta))
    ckm = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/concl_k.jsonl")}
    CK = defaultdict(list)
    if os.path.exists(f"{D}/runs/conclk_{tag}.jsonl"):
        for l in open(f"{D}/runs/conclk_{tag}.jsonl"):
            o = json.loads(l); m = ckm[o["id"]]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            if pa + pb: CK[(m["item"], m["cond"] if m.get("phr", "based") == "based" else m["cond"] + "_plain")].append((pa if m["yes_letter"] == "A" else pb) / (pa + pb))
    CK = {k: sum(v) / len(v) for k, v in CK.items()}
    items = sorted({k[0] for k in CK if k[1] == "full"})
    print(f"\n## {tag}")
    if CK:
        print(f"conclusion K: P(good|full) {sum(CK[(i, 'full')] for i in items) / len(items):.3f}  P(good|removed) {sum(CK[(i, 'removed')] for i in items) / len(items):.3f}  leak {ci([CK[(i, 'full')] - CK[(i, 'removed')] for i in items])}")
    if (items and (items[0], "full_plain") in CK):
        print(f"ablation, no 'Based only on what X knows': P(good|full) {sum(CK[(i, 'full_plain')] for i in items) / len(items):.3f}  removed {sum(CK[(i, 'removed_plain')] for i in items) / len(items):.3f}  leak {ci([CK[(i, 'full_plain')] - CK[(i, 'removed_plain')] for i in items])}")
    for mode in ("P", "EU"):
        plain = [P[(i, "full", mode)] - P[(i, "removed", mode)] for i in items if (i, "full", mode) in P and (i, "removed", mode) in P]
        line = f"{mode:3s} plain leak {ci(plain)}"
        br = [P[(i, "concl_full", mode)] - P[(i, "concl_removed", mode)] for i in items if (i, "concl_full", mode) in P and (i, "concl_removed", mode) in P]
        if br:
            line += f"  bridged leak {ci(br)}  P(with) bridged full {sum(P[(i, 'concl_full', mode)] for i in items) / len(items):.3f} removed {sum(P[(i, 'concl_removed', mode)] for i in items) / len(items):.3f}"
        print(line)
