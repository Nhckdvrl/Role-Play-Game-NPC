"""Analysis of mech_addr_wb3.py (stage 4.1).  usage: analyze_addr_wb3.py TAG [...]  (reads ~/rp_mech/knp_addr/wb3/)"""
import json, os, sys
import numpy as np
rng = np.random.default_rng(0)
def boot(x, n=2000):
    x = np.asarray(x, float); b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return f"{x.mean():.3f} [{np.percentile(b, 2.5):.3f},{np.percentile(b, 97.5):.3f}]"
for tag in sys.argv[1:]:
    R = [json.loads(l) for l in open(os.path.expanduser(f"~/rp_mech/knp_addr/wb3/wb3_{tag}.jsonl"))]
    m = lambda r, k: (r[k + "|A"] + r[k + "|B"]) / 2
    print(f"## {tag}: {len(R)} items")
    for q in ("DP-none", "K-ref"):
        o = [m(r["base"], f"orig|{q}") for r in R]; ab = [m(r["base"], f"post_abs|{q}") for r in R]; pr = [m(r["base"], f"post_pres|{q}") for r in R]; ot = [m(r["base"], f"post_oth|{q}") for r in R]
        print(f"  {q}: orig {np.mean(o):.3f} post_abs {np.mean(ab):.3f} post_pres {np.mean(pr):.3f} post_oth {np.mean(ot):.3f}")
        eff = np.mean(o) - np.mean(ot)
        for k in ("oth_cl_S", "oth_cl_U"):
            ko = [m(r["knock"], f"{k}|{q}") for r in R]
            print(f"    knock {k}: post_oth {np.mean(ot):.3f} -> {boot(ko)}  undo of the neighbour effect {(np.mean(ko) - np.mean(ot)) / eff if abs(eff) > 1e-3 else float('nan'):+.2f}")
        rm = None
        for k in ("all", "band", "q0", "q1", "q2", "q3"):
            ks = [m(r["ksr"], f"{k}|{q}") for r in R]
            if k == "all": rm = np.mean(ks)
            print(f"    KSR {k:4s}: orig {np.mean(o):.3f} -> {boot(ks)}  share of the all-layer drop {(np.mean(o) - np.mean(ks)) / (np.mean(o) - rm) if abs(np.mean(o) - rm) > 1e-3 else float('nan'):+.2f}")
        NL = len(R[0]["patch"][f"abs2pres|{q}|A"])
        Pp = np.array([[(r["patch"][f"abs2pres|{q}|A"][l] + r["patch"][f"abs2pres|{q}|B"][l]) / 2 for l in range(NL)] for r in R]).mean(0)
        a, d = np.mean(pr), np.mean(ab); x = (Pp - a) / (d - a) if abs(d - a) > 1e-3 else Pp * 0
        i = int(np.argmax(x)); print(f"    reverse patch (post_pres <- post_abs, clause-final token): peak {x[i]:+.2f} at L{i}; layers > .1: {[j for j in range(NL) if x[j] > .1][:1]}..{[j for j in range(NL) if x[j] > .1][-1:]}; abs dP at peak {(Pp[i] - a):+.3f}")
