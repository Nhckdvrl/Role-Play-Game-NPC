"""Freeze 1 analysis (FREEZE1_PROTOCOL.md): C1-C4 on the test1 split with family-level bootstrap (2000 resamples).
Inputs (score files written by score_abcd_main.py on the frozen test prompt files):
  ~/rp_mech/freeze1/m2_TAG.jsonl  (freeze1_m2.jsonl: lexically balanced / prior-belief location tasks, full / view, 2 options)
  ~/rp_mech/freeze1/m3_TAG.jsonl  (freeze1_m3.jsonl: semantic rule task, full / view)
  ~/rp_mech/freeze1/tp_TAG.jsonl  (freeze1_tp.jsonl: notes none / neg / pos / byst_cf (prior), none / neg / unc / byst_other (lex))
  ~/rp_mech/freeze1/mask_TAG.jsonl (mech_mask_matrix.py on matrix2 test1, C4; white-box models only)
usage: freeze1_analyze.py TAG [TAG ...]"""
import json
import math
import os
import random
import sys
from collections import defaultdict

H = os.path.expanduser; F = H("~/rp_mech/freeze1")
fams = {f["fid"]: f for f in json.load(open(H("~/rp_mech/matrix/families.json")))}


def lp(o):
    pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); return pa / ((pa + pb) or 1)


def boot(per_fam, stat=lambda xs: sum(xs) / len(xs), n=2000):
    if not per_fam:
        return float("nan"), float("nan"), float("nan")
    keys = sorted(per_fam); vals = [per_fam[k] for k in keys]; rng = random.Random(0)
    est = stat(vals); bs = sorted(stat([vals[rng.randrange(len(vals))] for _ in vals]) for _ in range(n))
    return est, bs[int(.025 * n)], bs[int(.975 * n) - 1]


def fmt(t):
    return f"{t[0]:.2f} [{t[1]:.2f},{t[2]:.2f}]"


def tv_cells(P, design_key, getkey):
    """P: (fid, cc, wr, role, v, D, mode) -> P(option0). returns per-family mean TV for (v, unk/kn)"""
    out = defaultdict(lambda: defaultdict(list))
    for (fid, cc, wr, role, v, d, mode), p in P.items():
        fi = int(d[1])
        if cc[fi - 1] != "0":
            continue
        c1 = ("1" + cc[1]) if fi == 1 else (cc[0] + "1"); q = P.get((fid, c1, wr, role, v, d, mode))
        if q is None:
            continue
        nm = fams[fid]["names"]; kf = 1 if role == nm[0][0] else 2
        out[(v, "kn" if fi == kf else "unk")][fid].append(abs(p - q))
    return {k: {f: sum(x) / len(x) for f, x in d_.items()} for k, d_ in out.items()}


for tag in sys.argv[1:]:
    print(f"## Freeze 1, {tag}")
    # C1 location (lex / prior)
    fn = f"{F}/m2_{tag}.jsonl"
    if os.path.exists(fn):
        for design in ("lex", "prior"):
            acc = defaultdict(list)
            for l in open(fn):
                o = json.loads(l); f = o["id"].split("|")
                if f[1] != design or f[5] == "K" or not f[8].startswith("2o"):
                    continue
                p = lp(o); acc[(f[0], f[2], f[3], f[4], f[5], f[6], f[7])].append(p if f[8] == "2o1" else 1 - p)
            P = {k: sum(x) / len(x) for k, x in acc.items()}; T = tv_cells(P, design, None)
            unk, kn, vw = T[("full", "unk")], T[("full", "kn")], T[("view", "unk")]
            ratio = boot({f: (unk[f], kn[f]) for f in unk}, lambda xs: sum(a for a, b in xs) / max(1e-9, sum(b for a, b in xs)))
            gap = boot({f: unk[f] - vw[f] for f in unk})
            print(f"  C1 {design:5s}: unseen {fmt(boot(unk))}  seen {fmt(boot(kn))}  unseen/seen {fmt(ratio)}  unseen - view {fmt(gap)}")
    fn = f"{F}/m3_{tag}.jsonl"
    if os.path.exists(fn):
        acc = defaultdict(list)
        for l in open(fn):
            o = json.loads(l); f = o["id"].split("|")
            if f[4] == "K":
                continue
            p = lp(o); acc[tuple(f[:7])].append(p if f[7] == "1" else 1 - p)
        P = {k: sum(x) / len(x) for k, x in acc.items()}; T = tv_cells(P, "sem", None)
        unk, kn, vw = T[("full", "unk")], T[("full", "kn")], T[("view", "unk")]
        ratio = boot({f: (unk[f], kn[f]) for f in unk}, lambda xs: sum(a for a, b in xs) / max(1e-9, sum(b for a, b in xs)))
        print(f"  C1 sem  : unseen {fmt(boot(unk))}  seen {fmt(boot(kn))}  unseen/seen {fmt(ratio)}  unseen - view {fmt(boot({f: unk[f] - vw[f] for f in unk}))}")
    # C2 / C3 (transplant notes)
    fn = f"{F}/tp_{tag}.jsonl"
    if os.path.exists(fn):
        acc = defaultdict(list)
        for l in open(fn):
            o = json.loads(l); f = o["id"].split("|"); p = lp(o)
            acc[tuple(f[1:10])].append(p if f[10] == "1" else 1 - p)   # fid design cc wr role note D task mode
        P = {k: sum(x) / len(x) for k, x in acc.items()}
        tvf = defaultdict(lambda: defaultdict(list)); prf = defaultdict(lambda: defaultdict(list))
        for (fid, design, cc, wr, role, v, d, task, mode), p in P.items():
            fi = int(d[1]); nm = fams[fid]["names"]; kf = 1 if role == nm[0][0] else 2
            if fi == kf or cc[fi - 1] != "0":
                continue
            c1 = ("1" + cc[1]) if fi == 1 else (cc[0] + "1"); q = P.get((fid, design, c1, wr, role, v, d, task, mode))
            if q is None:
                continue
            tvf[(design, v, task)][fid].append(abs(p - q))
            if design == "prior":
                k = int(fid.split("n")[1]); oth = int(cc[1]) if fi == 1 else int(cc[0]); pr = (k // 2 + oth + fi) % 2
                prf[(v, task)][fid].append(((p + q) / 2) if pr == 0 else 1 - (p + q) / 2)
        m = lambda d_: {f: sum(x) / len(x) for f, x in d_.items()}
        neg, pos = m(tvf[("prior", "neg", "search")]), m(tvf[("prior", "pos", "search")])
        print(f"  C2 prior search: TV neg {fmt(boot(neg))}  pos {fmt(boot(pos))}  neg - pos {fmt(boot({f: neg[f] - pos[f] for f in pos}))}")
        nl, ul = m(tvf[("lex", "neg", "search")]), m(tvf[("lex", "unc", "search")])
        print(f"     lex search (reported only): TV none {fmt(boot(m(tvf[('lex', 'none', 'search')])))}  neg {fmt(boot(nl))}  unc {fmt(boot(ul))}")
        for task in ("search", "tell"):
            no, bc = m(prf[("none", task)]), m(prf[("byst_cf", task)])
            print(f"  C3 {task:6s}: prior-belief share none {fmt(boot(no))}  bystander-different {fmt(boot(bc))}  drop {fmt(boot({f: no[f] - bc[f] for f in bc}))}")
    # C4 masking
    fn = f"{F}/mask_{tag}.jsonl"
    if os.path.exists(fn):
        acc = defaultdict(list)
        for l in open(fn):
            o = json.loads(l); f = o["id"].split("|"); wf = f[8][-1]
            for c in ("full", "view", "mask"):
                acc[(f[0], f[1], f[2], f[3], f[4], f[6], f[7], c)].append(o[c] if wf == "1" else 1 - o[c])
        P = {k: sum(x) / len(x) for k, x in acc.items()}
        for design in ("lex", "prior"):
            tv = defaultdict(lambda: defaultdict(list)); pr_ = defaultdict(lambda: defaultdict(list))
            for (fid, dz, cc, wr, role, d, mode, c), p in P.items():
                if dz != design:
                    continue
                fi = int(d[1]); nm = fams[fid]["names"]; kf = 1 if role == nm[0][0] else 2
                if fi == kf or cc[fi - 1] != "0":
                    continue
                c1 = ("1" + cc[1]) if fi == 1 else (cc[0] + "1"); q = P.get((fid, dz, c1, wr, role, d, mode, c))
                if q is None:
                    continue
                tv[c][fid].append(abs(p - q))
                if design == "prior":
                    k = int(fid.split("n")[1]); oth = int(cc[1]) if fi == 1 else int(cc[0]); pr = (k // 2 + oth + fi) % 2
                    pr_[c][fid].append(((p + q) / 2) if pr == 0 else 1 - (p + q) / 2)
            m = lambda d_: {f: sum(x) / len(x) for f, x in d_.items()}
            line = f"  C4 {design:5s}: TV " + "  ".join(f"{c} {fmt(boot(m(tv[c])))}" for c in ("full", "view", "mask"))
            if design == "prior":
                line += " | prior share " + "  ".join(f"{c} {fmt(boot(m(pr_[c])))}" for c in ("full", "view", "mask"))
            print(line)

# C5: MV test flip selectivity (story = unit).  S = P(know option | version the character knows) - P(| version they do not know);
# clean-view reference from the gold views of both versions.
import glob  # noqa: E402
FL = {(r["story"], r["pid"]): r for r in map(json.loads, open(H("~/rp_mech/mv/flip/flips.jsonl"))) if r["split"] == os.environ.get("MVSPLIT", "test")}
for tag in sys.argv[1:]:
    fb, ff = f"{F}/mvbase_{tag}.jsonl", f"{F}/mvflip_{tag}.jsonl"
    if not (os.path.exists(fb) and os.path.exists(ff)):
        continue
    P = defaultdict(list)
    for fn in (fb, ff):
        for l in open(fn):
            o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|"); pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            P[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    P = {k: sum(x) / len(x) for k, x in P.items()}
    for mode in ("P", "EU"):
        sel, ref = defaultdict(list), defaultdict(list)
        for (st, pid), r in FL.items():
            kv, nv = ("flipfull", "full") if r["correct"] == "with" else ("full", "flipfull")
            kw, nw = ("flipview", "view") if r["correct"] == "with" else ("view", "flipview")
            if all((st, pid, v, mode) in P for v in (kv, nv, kw, nw)):
                sel[st].append(P[(st, pid, kv, mode)] - P[(st, pid, nv, mode)]); ref[st].append(P[(st, pid, kw, mode)] - P[(st, pid, nw, mode)])
        if not sel:
            continue
        s_ = {k: sum(x) / len(x) for k, x in sel.items()}; r_ = {k: sum(x) / len(x) for k, x in ref.items()}
        frac = boot({k: (s_[k], r_[k]) for k in s_}, lambda xs: sum(a for a, b in xs) / max(1e-9, sum(b for a, b in xs)))
        print(f"  C5 MV {mode:2s} ({tag}, {len(s_)} stories): selectivity {fmt(boot(s_))}  clean-view reference {fmt(boot(r_))}  fraction {fmt(frac)}")
