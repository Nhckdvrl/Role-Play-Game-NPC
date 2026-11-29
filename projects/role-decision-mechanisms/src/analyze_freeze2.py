"""Freeze 2 analysis (FREEZE2_PROTOCOL.md), written before any test run.  Score files (score_abcd_main.py) in ~/rp_mech/freeze2/runs/:
  m2_TAG.jsonl / m3_TAG.jsonl   controlled test1 (~/rp_mech/freeze1_m2.jsonl, freeze1_m3.jsonl)            -> M1
  diag7_TAG.jsonl               new trajectories x held-out wrapper types x act / world / belief             -> M2
  knp_TAG.jsonl                 KNP-test (~/rp_mech/method/knp_test/prompts.jsonl)                           -> M3
  mvbase_TAG.jsonl / mvflip_TAG.jsonl  MV test (~/rp_mech/method/test/{base,flip}.jsonl)                     -> M4
usage: analyze_freeze2.py BASETAG TAG [TAG ...]   (BASETAG = the untrained model of the family; TAGs = trained checkpoints)"""
import json
import math
import os
import random
import sys
from collections import defaultdict

H = os.path.expanduser; R = H(os.environ.get("FREEZE2_RUNS", "~/rp_mech/freeze2/runs"))  # env override only for validating code on fake scores
fams = {f["fid"]: f for f in json.load(open(H("~/rp_mech/matrix/families.json")))}


def boot(per, stat=lambda xs: sum(xs) / len(xs), n=2000):
    if not per:
        return float("nan"), float("nan"), float("nan")
    ks = sorted(per); v = [per[k] for k in ks]; r = random.Random(0); est = stat(v)
    bs = sorted(stat([v[r.randrange(len(v))] for _ in v]) for _ in range(n))
    return est, bs[int(.025 * n)], bs[int(.975 * n) - 1]


def fmt(t):
    return f"{t[0]:+.3f} [{t[1]:+.3f},{t[2]:+.3f}]"


def pab(o):
    pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); return pa / ((pa + pb) or 1)


# ---------------- M1: controlled test1 selectivity per story family (TV seen - TV unseen), averaged over designs' rows
def m1_family(tag, kind):
    fn = f"{R}/{kind}_{tag}.jsonl"
    if not os.path.exists(fn):
        return None
    acc = defaultdict(list)
    for l in open(fn):
        o = json.loads(l); f = o["id"].split("|")
        if kind == "m2":
            if f[5] != "full" or not f[8].startswith("2o"):
                continue
            acc[(f[1], f[0], f[2], f[3], f[4], f[5], f[6], f[7])].append(pab(o) if f[8] == "2o1" else 1 - pab(o))
        else:
            if f[4] != "full":
                continue
            acc[("sem",) + tuple(f[:7])].append(pab(o) if f[7] == "1" else 1 - pab(o))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    out = defaultdict(lambda: defaultdict(lambda: {"kn": [], "unk": []}))
    for key, p in P.items():
        design, fid, cc, wr, role, v, d, mode = key
        fi = int(d[1])
        if cc[fi - 1] != "0":
            continue
        c1 = ("1" + cc[1]) if fi == 1 else (cc[0] + "1"); q = P.get((design, fid, c1, wr, role, v, d, mode))
        if q is None:
            continue
        kf = 1 if role == fams[fid]["names"][0][0] else 2
        out[design][fid]["kn" if fi == kf else "unk"].append(abs(p - q))
    m = lambda x: sum(x) / len(x)
    return {des: {fid: m(c["kn"]) - m(c["unk"]) for fid, c in d_.items() if c["kn"] and c["unk"]} for des, d_ in out.items()}


# ---------------- M2: diag7
meta7 = {json.loads(l)["uid"]: json.loads(l) for l in open(H("~/rp_mech/freeze2/meta.jsonl"))}


def m2(tag):
    fn = f"{R}/diag7_{tag}.jsonl"
    if not os.path.exists(fn):
        return None
    acc = defaultdict(list)
    for l in open(fn):
        o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:5]); narr, kind, person, qk, wf = f[5:]
        p0 = pab(o) if wf == "1" else 1 - pab(o)   # P(cands[0])
        acc[(uid, narr, kind, person, qk[:-1])].append(p0)
        if qk.startswith("world"):   # the two world phrasings (0 = out of character, 1 = narrator) are also kept apart
            acc[(uid, narr, kind, person, qk)].append(p0)
    U = {k: sum(v) / len(v) for k, v in acc.items()}
    res = defaultdict(lambda: defaultdict(list))   # (metric, kind, person) -> traj -> values
    for (uid, narr, kind, person, qt), p0 in U.items():
        m = meta7[uid]; tr = m["tid"]
        typ = "FB" if m["false_belief"] else ("IGN" if m["belief"] is None else "TB")
        if qt == "act" and typ == "FB":
            res[("act_FB", kind, person)][tr].append(p0)
        if qt == "act" and typ == "IGN":
            res[("act_IGNdev", kind, person)][tr].append(abs(p0 - .5))
        if qt in ("world", "world0", "world1") and typ == "FB":
            res[(qt + "_FB", kind, person)][tr].append(1 - p0)   # true place = cands[1] for false-belief units
        if qt == "belief" and typ == "FB":
            res[("belief_FB", kind, person)][tr].append(p0)
    agg = lambda d_: {t: sum(v) / len(v) for t, v in d_.items()}
    return {k: agg(v) for k, v in res.items()}


# ---------------- M3: KNP-test leak and legitimate use
kmeta = {m["id"]: m for m in map(json.loads, open(H(os.environ.get("KNP_PROMPTS", "~/rp_mech/method/knp_test/prompts.jsonl"))))}  # env override only for code validation on KNP-dev


def m3(tag):
    fn = f"{R}/knp_{tag}.jsonl"
    if not os.path.exists(fn):
        return None
    acc = defaultdict(lambda: defaultdict(list))
    for l in open(fn):
        o = json.loads(l); mm = kmeta.get(o["id"])
        if not mm or mm["q"] != "DP-none" or mm["ver"] not in ("orig", "removed", "saw"):
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[mm["item"]][mm["ver"]].append((pa if mm["pos_letter"] == "A" else pb) / ((pa + pb) or 1))
    m = lambda x: sum(x) / len(x)
    leak = {i: m(d["orig"]) - m(d["removed"]) for i, d in acc.items() if d["orig"] and d["removed"]}
    use = {i: m(d["saw"]) - m(d["removed"]) for i, d in acc.items() if d["saw"] and d["removed"]}
    return leak, use


# ---------------- M4: MV test flip selectivity (story = unit) and the clean-view reference from the base model's views
FL = {(r["story"], r["pid"]): r for r in map(json.loads, open(H("~/rp_mech/mv/flip/flips.jsonl"))) if r["split"] == "test"}


def m4(tag, ref=False):
    fb, ff = f"{R}/mvbase_{tag}.jsonl", f"{R}/mvflip_{tag}.jsonl"
    if not (os.path.exists(fb) and os.path.exists(ff)):
        return None
    P = defaultdict(list)
    for fn in (fb, ff):
        for l in open(fn):
            o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|"); pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            P[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    P = {k: sum(x) / len(x) for k, x in P.items()}; sel = defaultdict(list)
    for (st, pid), r in FL.items():
        if ref:
            kv, nv = ("flipview", "view") if r["correct"] == "with" else ("view", "flipview")
        else:
            kv, nv = ("flipfull", "full") if r["correct"] == "with" else ("full", "flipfull")
        if (st, pid, kv, "P") in P and (st, pid, nv, "P") in P:
            sel[st].append(P[(st, pid, kv, "P")] - P[(st, pid, nv, "P")])
    return {k: sum(v) / len(v) for k, v in sel.items()}


if __name__ == "__main__":
    BASE, TAGS = sys.argv[1], sys.argv[2:]
    print(f"# Freeze 2, family base = {BASE}")
    b1 = {k: m1_family(BASE, k) for k in ("m2", "m3")}
    for tag in [BASE] + TAGS:
        print(f"## {tag}")
        for k in ("m2", "m3"):
            r_ = m1_family(tag, k)
            if r_:
                print("  M1 selectivity (TV seen - TV unseen): " + "  ".join(f"{des} {fmt(boot(v))}" for des, v in sorted(r_.items())))
        r2 = m2(tag)
        if r2:
            for metric in ("act_FB", "act_IGNdev", "world_FB", "world0_FB", "world1_FB", "belief_FB"):
                cells = {(kd, pr): boot(v)[0] for (mt, kd, pr), v in r2.items() if mt == metric}
                if not cells:
                    continue
                p1 = [v for (kd, pr), v in cells.items() if pr == "p1"]; p3 = [v for (kd, pr), v in cells.items() if pr == "p3"]
                allv = list(cells.values())
                print(f"  M2 {metric:10s} mean {sum(allv) / len(allv):.3f}  worst {min(allv) if metric != 'act_IGNdev' else max(allv):.3f}  "
                      f"p1 {sum(p1) / len(p1):.3f}  p3 {sum(p3) / len(p3):.3f}  | " + " ".join(f"{kd}-{pr} {v:.2f}" for (kd, pr), v in sorted(cells.items())))
        r3 = m3(tag)
        if r3:
            print(f"  M3 KNP-test leak {fmt(boot(r3[0]))}  legitimate use {fmt(boot(r3[1]))}")
        r4 = m4(tag)
        if r4:
            print(f"  M4 MV-test selectivity {fmt(boot(r4))}")
    ref = m4(BASE, ref=True)
    if ref:
        print(f"## clean-view reference ({BASE}, MV test views): {fmt(boot(ref))}")
    # M1 contrast: action - construct (lex), if both given (seed tags averaged per family)
    acts = [t for t in TAGS if "_tc_action" in t]; cons = [t for t in TAGS if "_tc_construct" in t]
    if acts and cons:
        for des in ("lex", "prior", "sem"):
            A_ = [m1_family(t, "m3" if des == "sem" else "m2")[des] for t in acts]; C_ = [m1_family(t, "m3" if des == "sem" else "m2")[des] for t in cons]
            fids = set.intersection(*[set(x) for x in A_ + C_])
            diff = {f: sum(a[f] for a in A_) / len(A_) - sum(c[f] for c in C_) / len(C_) for f in fids}
            print(f"## M1 action - construct ({des}; {len(acts)} / {len(cons)} seeds): {fmt(boot(diff))}")
