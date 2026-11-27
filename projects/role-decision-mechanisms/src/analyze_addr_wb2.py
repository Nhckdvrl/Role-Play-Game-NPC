"""Analysis of the E42 follow-ups (mech_addr_wb2.py; FEEDBACK_REVIEW_2026-11-27.md sections 6.4, 6.9 stage 3).
usage: analyze_addr_wb2.py TAG [...]   (reads ~/rp_mech/knp_addr/wb2/)

  behaviour : P(knowledge answer) for D (DP-none) and K (K-ref; P(yes, the character knows)) per version
  probes    : ridge (dual), 5-fold by item, per layer:
              final position, D and K: pre_abs vs pre_pres (length-matched access flip), pre_abs vs pre_oth (subject swap),
              orig vs pre_abs (the E42 contrast), post_abs vs post_pres; transfer K -> D for pre_abs vs pre_pres;
              tokens in pre: S first / S last / next-sentence last token, pre_abs vs pre_pres and pre_abs vs pre_oth
  knock     : post_abs, clause cannot read S (cl_S) vs an equal-length span before S (cl_U); undo = share of the post effect removed
  patch     : clause-final token of post_abs <- donor post_pres / post_oth, layer by layer; normalised (P - P_abs) / (P_donor - P_abs)"""
import json
import os
import sys

import numpy as np

sys.argv, _args = sys.argv[:1], sys.argv[1:]
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("a1", os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyze_addr_wb.py"))
src = open(spec.origin).read().split("for tag in sys.argv[1:]:")[0]
exec(src)  # boot, probe
W = os.path.expanduser("~/rp_mech/knp_addr/wb2")

for tag in _args:
    R = [json.loads(l) for l in open(f"{W}/wb2_{tag}.jsonl")]
    Z = dict(np.load(f"{W}/hid2_{tag}.npz")) if os.path.exists(f"{W}/hid2_{tag}.npz") else None
    m = lambda r, k: (r["base"][f"{k}|A"] + r["base"][f"{k}|B"]) / 2
    print(f"## {tag}: {len(R)} items")
    for q in ("DP-none", "K-ref"):
        print(f"behaviour {q:7s}", " ".join(f"{v} {np.mean([m(r, f'{v}|{q}') for r in R]):.3f}" for v in ("orig", "pre_abs", "pre_pres", "pre_oth", "post_abs", "post_pres", "post_oth")))
    for q in ("DP-none", "K-ref"):
        o = np.mean([m(r, f"orig|{q}") for r in R]); a = np.mean([m(r, f"post_abs|{q}") for r in R]); eff = o - a
        for k in ("cl_S", "cl_U"):
            ko = [(r["knock"][f"{k}|{q}|A"] + r["knock"][f"{k}|{q}|B"]) / 2 for r in R]
            print(f"knock {q:7s} {k}: post_abs {a:.3f} -> {boot(ko)}  orig {o:.3f}  undo {(np.mean(ko) - a) / eff if abs(eff) > 1e-3 else float('nan'):+.2f}")
    NL = len(R[0]["patch"]["post_pres|DP-none|A"])
    for q in ("DP-none", "K-ref"):
        a = np.mean([m(r, f"post_abs|{q}") for r in R])
        for dv in ("post_pres", "post_oth"):
            d = np.mean([m(r, f"{dv}|{q}") for r in R])
            P = np.array([[(r["patch"][f"{dv}|{q}|A"][l] + r["patch"][f"{dv}|{q}|B"][l]) / 2 for l in range(NL)] for r in R]).mean(0)
            print(f"patch {q:7s} <- {dv:9s} (abs {a:.3f}, donor {d:.3f}) normalised by layer: " + " ".join(f"{(p - a) / (d - a) if abs(d - a) > 1e-3 else 0:+.2f}" for p in P))
    if Z is None:
        print("(no hidden states yet)"); continue
    lay = list(range(0, NL, max(1, NL // 9))) + [NL - 1]
    print(f"probes (accuracy, layers {','.join(map(str, lay))})")
    rows = [("D pre_abs vs pre_pres", "F_pre_abs_DP-none", "F_pre_pres_DP-none"), ("D pre_abs vs pre_oth", "F_pre_abs_DP-none", "F_pre_oth_DP-none"),
            ("D orig vs pre_abs", "F_orig_DP-none", "F_pre_abs_DP-none"), ("D post_abs vs post_pres", "F_post_abs_DP-none", "F_post_pres_DP-none"),
            ("K pre_abs vs pre_pres", "F_pre_abs_K-ref", "F_pre_pres_K-ref"), ("K pre_abs vs pre_oth", "F_pre_abs_K-ref", "F_pre_oth_K-ref"),
            ("K post_abs vs post_pres", "F_post_abs_K-ref", "F_post_pres_K-ref")]
    for nm, a, b in rows:
        print(f"  {nm:26s}", " ".join(f"{probe(Z[a][:, l], Z[b][:, l]):.2f}" for l in lay))
    print(f"  {'transfer K->D pre abs/pres':26s}", " ".join(f"{probe(Z['F_pre_abs_K-ref'][:, l], Z['F_pre_pres_K-ref'][:, l], Xt0=Z['F_pre_abs_DP-none'][:, l], Xt1=Z['F_pre_pres_DP-none'][:, l]):.2f}" for l in lay))
    for p in ("Sfirst", "Slast", "next"):
        for other in ("pres", "oth"):
            print(f"  {'tok ' + p + ' abs vs ' + other:26s}", " ".join(f"{probe(Z[f'T_pre_abs_{p}'][:, l], Z[f'T_pre_{other}_{p}'][:, l]):.2f}" for l in lay))
