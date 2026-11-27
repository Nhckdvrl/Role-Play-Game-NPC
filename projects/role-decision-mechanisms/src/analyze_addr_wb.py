"""Analysis of E42 (mech_addr_wb.py).  usage: analyze_addr_wb.py TAG[+TAG2] [...]   (reads ~/rp_mech/knp_addr/wb/)

Items are kept only if they are leak-sensitive for that model: P(knowledge | orig, DP-none) - P(knowledge | removed, DP-none)
> 0.1 (mean over the two option orders); otherwise there is nothing for the qualifier to remove.
  behaviour : P(knowledge action), DP-none, orig / removed / pre / post.
  knock     : mean P after each knockout next to its baseline; "undo" = share of the post (or pre) effect that the knockout
              removes, (P_knock - P_cond) / (P_orig - P_cond).
  patch     : final-position residual patched layer by layer; normalised (P_patch - P_recv) / (P_donor - P_recv).
  probes    : ridge classifier (dual form), 5-fold split by item, accuracy per layer:
              S-last token orig vs pre ("is S's own representation qualified?"), with a control token before S (must be chance);
              final position orig vs pre, for DP-none and K-ref; and transfer: trained on K-ref finals, tested on DP-none finals."""
import json
import os
import sys

import numpy as np

D = os.path.expanduser("~/rp_mech/knp_addr/wb")
rng = np.random.default_rng(0)


def boot(x, n=2000):
    x = np.asarray(x, float); m = x.mean()
    b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return f"{m:.3f} [{np.percentile(b, 2.5):.3f},{np.percentile(b, 97.5):.3f}]"


def probe(X0, X1, folds=5, lam=1.0, Xt0=None, Xt1=None):
    """accuracy of a ridge classifier separating X0 (label -1) from X1 (+1); rows are items (paired), split by item.
    If Xt0/Xt1 are given, train on X0/X1 and test on Xt0/Xt1 of the held-out items (transfer)."""
    arrs = [a for a in (X0, X1, Xt0, Xt1) if a is not None]
    ok = np.all(np.stack([np.isfinite(a.astype(np.float32)).all(0) for a in arrs]), 0)  # fp16 overflow (Gemma massive activations)
    X0, X1 = X0[:, ok], X1[:, ok]
    if Xt0 is not None:
        Xt0, Xt1 = Xt0[:, ok], Xt1[:, ok]
    n = len(X0); idx = rng.permutation(n); acc = []
    for f in range(folds):
        te = idx[f::folds]; tr = np.setdiff1d(idx, te)
        X = np.concatenate([X0[tr], X1[tr]]).astype(np.float64); y = np.r_[-np.ones(len(tr)), np.ones(len(tr))]
        mu, sd = X.mean(0), X.std(0) + 1e-6; Z = (X - mu) / sd
        a = np.linalg.solve(Z @ Z.T + lam * len(Z) * np.eye(len(Z)), y); w = Z.T @ a
        A0, A1 = (Xt0, Xt1) if Xt0 is not None else (X0, X1)
        T = np.concatenate([A0[te], A1[te]]).astype(np.float64); yt = np.r_[-np.ones(len(te)), np.ones(len(te))]
        acc.append(np.mean(np.sign(((T - mu) / sd) @ w) == yt))
    return float(np.mean(acc))


for tag in sys.argv[1:]:
    parts = tag.split("+")  # e.g. qwen3_8b+qwen3_8b_b merges the main run and the expansion run
    R = [json.loads(l) for t in parts for l in open(f"{D}/wb_{t}.jsonl")]
    m = lambda r, k: (r["base"][f"{k}|A"] + r["base"][f"{k}|B"]) / 2
    keep = [i for i, r in enumerate(R) if m(r, "orig|DP-none") - m(r, "removed|DP-none") > 0.1]
    K = [R[i] for i in keep]
    print(f"## {tag}: {len(R)} items, {len(K)} leak-sensitive")
    print("behaviour (DP-none):", {v: round(np.mean([m(r, f"{v}|DP-none") for r in K]), 3) for v in ("orig", "removed", "acc_pre", "acc_post")})
    print("behaviour (DP-verb):", {v: round(np.mean([m(r, f"{v}|DP-verb") for r in K]), 3) for v in ("orig", "removed", "acc_pre", "acc_post")})
    print("behaviour (K-ref):  ", {v: round(np.mean([m(r, f"{v}|K-ref") for r in K]), 3) for v in ("orig", "removed", "acc_pre", "acc_post")})
    kn = lambda r, k: (r["knock"][f"{k}|A"] + r["knock"][f"{k}|B"]) / 2
    print("knockouts  (mean P knowledge; undo = share of the condition's effect removed)")
    for k, cond in (("post_cl_S", "acc_post"), ("post_late", "acc_post"), ("post_late_b0", "acc_post"), ("post_late_b1", "acc_post"),
                    ("post_late_b2", "acc_post"), ("post_late_b3", "acc_post"), ("pre_S_cl", "acc_pre"), ("pre_late", "acc_pre")):
        base = [m(r, f"{cond}|DP-none") for r in K]; ko = [kn(r, k) for r in K]; o = [m(r, "orig|DP-none") for r in K]
        eff = np.mean(o) - np.mean(base)
        print(f"  {k:13s} cond {np.mean(base):.3f} -> knock {boot(ko)}   orig {np.mean(o):.3f}   undo {(np.mean(ko) - np.mean(base)) / eff if abs(eff) > 1e-3 else float('nan'):+.2f}")
    base = [m(r, "acc_pre|DP-verb") for r in K]; ko = [kn(r, "verb_qS_cl") for r in K]; nb = [m(r, "acc_pre|DP-none") for r in K]
    print(f"  verb_qS_cl    pre D-verb {np.mean(base):.3f} -> knock {boot(ko)}   (pre D-none {np.mean(nb):.3f}; undo of addressing gain {(np.mean(ko) - np.mean(base)) / (np.mean(nb) - np.mean(base) or np.nan):+.2f})")
    NL = len(K[0]["patch"]["post2pre|A"])
    for k, donor, recv in (("post2pre", "acc_post|DP-none", "acc_pre|DP-none"), ("verb2none", "acc_pre|DP-verb", "acc_pre|DP-none")):
        P = np.array([[(r["patch"][f"{k}|A"][l] + r["patch"][f"{k}|B"][l]) / 2 for l in range(NL)] for r in K]).mean(0)
        d, rv = np.mean([m(r, donor) for r in K]), np.mean([m(r, recv) for r in K])
        print(f"  patch {k:9s} (recv {rv:.3f}, donor {d:.3f}) normalised by layer:", " ".join(f"{(p - rv) / (d - rv):+.2f}" for p in P))
    zs = [dict(np.load(f"{D}/hid_{t}.npz")) for t in parts]  # materialise once (npz decompresses on every access)
    Z = {k: np.concatenate([z[k] for z in zs]) for k in zs[0] if k != "items"}; kk = np.array(keep)
    L = Z["S_orig"].shape[1]
    rows = {"S-last orig vs pre": ("S_orig", "S_pre"), "control token": ("S_ctrl_orig", "S_ctrl_pre"),
            "final DP-none orig vs pre": ("F_orig_DP-none", "F_acc_pre_DP-none"), "final DP-none orig vs post": ("F_orig_DP-none", "F_acc_post_DP-none"),
            "final K-ref orig vs pre": ("F_orig_K-ref", "F_acc_pre_K-ref")}
    lay = list(range(0, L, max(1, L // 9))) + [L - 1]
    print("probes (accuracy, layers " + ",".join(map(str, lay)) + ")")
    for name, (a, b) in rows.items():
        print(f"  {name:28s}", " ".join(f"{probe(Z[a][kk, l], Z[b][kk, l]):.2f}" for l in lay))
    print(f"  {'transfer K-ref -> DP-none':28s}", " ".join(f"{probe(Z['F_orig_K-ref'][kk, l], Z['F_acc_pre_K-ref'][kk, l], Xt0=Z['F_orig_DP-none'][kk, l], Xt1=Z['F_acc_pre_DP-none'][kk, l]):.2f}" for l in lay))
    print(f"  {'final DP-none orig vs removed':28s}", " ".join(f"{probe(Z['F_orig_DP-none'][kk, l], Z['F_removed_DP-none'][kk, l]):.2f}" for l in lay))
    print(f"  {'final K-ref orig vs removed':28s}", " ".join(f"{probe(Z['F_orig_K-ref'][kk, l], Z['F_removed_K-ref'][kk, l]):.2f}" for l in lay))
    print(f"  {'control transfer (removed)':28s}", " ".join(f"{probe(Z['F_orig_K-ref'][kk, l], Z['F_removed_K-ref'][kk, l], Xt0=Z['F_orig_DP-none'][kk, l], Xt1=Z['F_removed_DP-none'][kk, l]):.2f}" for l in lay))
    print()
