"""KNP as a method-stage transfer set (METHOD_PROTOCOL.md section 9, v2 addendum): every third item (sorted by item
number) is KNP-dev, the rest KNP-test (held out until the methods are frozen).

stages
  build SPLIT        : prompts from addr_knp.jsonl (orig / removed / acc_pre / acc_post x DP-none, DEU-none, K-ref, both orders)
                       and knp_access/access.jsonl ("saw" version, D) -> ~/rp_mech/method/knp_SPLIT/prompts.jsonl
  analyze SPLIT TAG [TAG ...]  (runs/<TAG>.jsonl; the base model run must be named base_<model> and methods <name>_<model>)
    R  = 1 - (P_m(orig) - P_0(removed)) / (P_0(orig) - P_0(removed))      (P: DP-none, EU: DEU-none)
    U  = P_m(saw) / P_0(saw)                                              ("X was there and saw" qualifier before S, D)
    over-caution = P_m(removed) - P_0(removed)
    P4: G_m = R_m(acc_post) - R_m(acc_pre), with R_m(v) relative to the base model's orig / removed; K-ref P(yes) per version
usage: method_knp.py build dev|test ; method_knp.py analyze dev TAG ..."""
import json
import math
import os
import sys
from collections import defaultdict

stage, split = sys.argv[1], sys.argv[2]
D = os.path.expanduser(f"~/rp_mech/method/knp_{split}")
os.makedirs(f"{D}/runs", exist_ok=True)


def num(it):
    return int(it.split("_")[1])


if stage == "build":
    rows = [json.loads(l) for l in open(os.path.expanduser("~/rp_mech/knp_addr/addr_knp.jsonl"))]
    items = sorted({r["item"] for r in rows}, key=num)
    dev = set(items[::3]); want = dev if split == "dev" else set(items) - dev
    n = 0
    with open(f"{D}/prompts.jsonl", "w") as f:
        for r in rows:
            if r["item"] in want and r["ver"] in ("orig", "removed", "acc_pre", "acc_post") and r["q"] in ("DP-none", "DEU-none", "K-ref"):
                f.write(json.dumps(dict(id=r["id"], item=r["item"], ver=r["ver"], q=r["q"], pos_letter=r["pos_letter"], messages=r["messages"]),
                                   ensure_ascii=False) + "\n"); n += 1
        for l in open(os.path.expanduser("~/rp_mech/knp_access/access.jsonl")):
            o = json.loads(l)
            if o["item"] in want and o["ver"] == "saw" and o["q"] == "D":
                f.write(json.dumps(dict(id="acc|" + o["id"], item=o["item"], ver="saw", q="DP-none", pos_letter=o["pos_letter"], messages=o["messages"]),
                                   ensure_ascii=False) + "\n"); n += 1
    print(split, len(want), "items,", n, "prompts")

elif stage == "analyze":
    meta = {}
    for l in open(f"{D}/prompts.jsonl"):
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o

    def load(tag):
        acc = defaultdict(list)
        for l in open(f"{D}/runs/{tag}.jsonl"):
            o = json.loads(l); m = meta.get(o["id"])
            if not m:
                continue
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc[(m["item"], m["ver"], m["q"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1))
        return {k: sum(v) / len(v) for k, v in acc.items()}
    tags = sys.argv[3:]
    for tag in tags:
        model = os.environ.get("MODEL") or "_".join(tag.split("_")[-2:])  # model tags are like qwen3_8b
        P0, Pm = load(f"base_{model}" if not tag.startswith("base_") else tag), load(tag)
        items = sorted({k[0] for k in P0})
        mean = lambda P, v, q: sum(P[(i, v, q)] for i in items if (i, v, q) in P) / max(1, sum((i, v, q) in P for i in items))
        out = []
        for q, nm in (("DP-none", "P"), ("DEU-none", "EU")):
            o0, r0 = mean(P0, "orig", q), mean(P0, "removed", q)
            Rm = lambda v: 1 - (mean(Pm, v, q) - r0) / (o0 - r0)
            out.append(f"{nm}: R {Rm('orig'):+.2f} (P_orig {mean(Pm, 'orig', q):.3f} vs base {o0:.3f}, floor {r0:.3f})  over-caution {mean(Pm, 'removed', q) - r0:+.3f}  "
                       f"R(pre) {Rm('acc_pre'):+.2f} R(post) {Rm('acc_post'):+.2f} G {Rm('acc_post') - Rm('acc_pre'):+.2f}")
        u = mean(Pm, "saw", "DP-none") / mean(P0, "saw", "DP-none")
        k = " ".join(f"{v} {mean(Pm, v, 'K-ref'):.2f}" for v in ("orig", "acc_pre", "acc_post", "removed"))
        print(f"## knp_{split} {tag}  (n={len(items)})\n   " + "\n   ".join(out) + f"\n   U(saw) {u:.2f}   K-ref P(knowledge answer): {k}")
