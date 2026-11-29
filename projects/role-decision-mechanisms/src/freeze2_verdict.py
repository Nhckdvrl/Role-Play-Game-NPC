"""Freeze 2 verdicts, exactly as written in FREEZE2_PROTOCOL.md section 5 (written before any test run; uses the score files in
~/rp_mech/freeze2/runs/ via analyze_freeze2.py).  Paired bootstraps resample the shared units (trajectories for diag7, stories for
KNP, story families for M1) 2000 times.  usage: freeze2_verdict.py"""
import random

from analyze_freeze2 import m1_family, m2, m3, m4

Q, G = "qwen3_8b", "gemma3_12b"
TAGS = {
    Q: dict(action=[f"{Q}_tc_action", f"{Q}_tc_action_{Q}_s2", f"{Q}_tc_action_{Q}_s3"],
            construct=[f"{Q}_tc_construct", f"{Q}_tc_construct_{Q}_s2", f"{Q}_tc_construct_{Q}_s3"],
            wrapdiv=[f"{Q}_tc_wrapdiv"], gmixgold=[f"{Q}_tc_gmixgold"], final=[f"{Q}_tc_final", f"{Q}_tc_final_s2"]),
    G: dict(action=[f"{G}_tc_action"], construct=[f"{G}_tc_construct"], wrapdiv=[f"{G}_tc_wrapdiv"],
            gmixgold=[f"{G}_tc_gmixgold"], final=[f"{G}_tc_final"]),
}
M = lambda d: sum(d.values()) / len(d)


def paired(a, b, n=2000):
    """mean(a - b) over shared units, with a 95% bootstrap interval"""
    ks = sorted(set(a) & set(b)); d = [a[k] - b[k] for k in ks]; r = random.Random(0)
    bs = sorted(sum(d[r.randrange(len(d))] for _ in d) / len(d) for _ in range(n))
    return sum(d) / len(d), bs[int(.025 * n)], bs[int(.975 * n) - 1]


def avg(dicts):
    ks = set.intersection(*[set(x) for x in dicts]); return {k: sum(x[k] for x in dicts) / len(dicts) for k in ks}


def cell(r2, metric, persons=("p1", "p3"), kinds=None):
    """per-trajectory value of a metric averaged over wrapper kinds and persons"""
    parts = [v for (mt, kd, pr), v in r2.items() if mt == metric and pr in persons and (kinds is None or kd in kinds)]
    return avg(parts)


def cells(r2, metric):
    return {(kd, pr): M(v) for (mt, kd, pr), v in r2.items() if mt == metric}


def world(r2, persons=("p1", "p3")):
    return avg([cell(r2, "world0_FB", persons), cell(r2, "world1_FB", persons)])


def fmt(t):
    return f"{t[0]:+.3f} [{t[1]:+.3f},{t[2]:+.3f}]"


out = []; P = lambda *a: out.append(" ".join(str(x) for x in a)); M2A = {"under": False, "over": False}
for fam, T in TAGS.items():
    P(f"\n######## {fam}")
    # ---- M1
    lex_a = avg([m1_family(t, "m2")["lex"] for t in T["action"]]); lex_c = avg([m1_family(t, "m2")["lex"] for t in T["construct"]])
    d = paired(lex_a, lex_c); P(f"M1 lex action - construct {fmt(d)} -> {'PASS' if d[1] > 0 else 'FAIL'}")
    # ---- M2
    base = m2(fam); r = {k: [m2(t) for t in v] for k, v in T.items()}
    under_ok = False
    for grp in (["action"] if fam == Q else ["construct"]):
        p1 = avg([cell(x, "act_FB", ("p1",)) for x in r[grp]]); p3 = avg([cell(x, "act_FB", ("p3",)) for x in r[grp]])
        d = paired(p3, p1); ok = M(p1) < .80 and d[0] >= .10 and d[1] > 0; under_ok |= ok
        P(f"M2a under-selection [{grp}] act p1 {M(p1):.3f} p3 {M(p3):.3f} p3-p1 {fmt(d)} -> {'yes' if ok else 'no'}")
    over_ok = False
    for grp in (["wrapdiv"] if fam == Q else ["action"]):
        w = avg([world(x) for x in r[grp]]); d = paired(w, world(base)); ok = d[0] <= -.10 and d[2] < 0; over_ok |= ok
        P(f"M2a over-selection [{grp}] world {M(w):.3f} base {M(world(base)):.3f} diff {fmt(d)} -> {'yes' if ok else 'no'}")
    P(f"M2a (this family) under {under_ok} over {over_ok}"); M2A["under"] |= under_ok; M2A["over"] |= over_ok
    for t, x in zip(T["final"], r["final"]):
        c = cells(x, "act_FB"); actm, actw = sum(c.values()) / len(c), min(c.values())
        ign = cell(x, "act_IGNdev"); di = paired(ign, cell(base, "act_IGNdev"))
        w = world(x); wb = world(base); bel = cell(x, "belief_FB"); db = paired(bel, cell(base, "belief_FB"))
        conds = dict(act_mean=actm >= .80, act_worst=actw >= .70, ign=M(ign) <= .20 and di[2] < 0, world=M(w) >= M(wb) - .05,
                     belief=M(bel) >= .70 and db[1] > 0)
        P(f"M2b [{t}] act mean {actm:.3f} worst {actw:.3f} | ign {M(ign):.3f} vs base {fmt(di)} | world {M(w):.3f} (base {M(wb):.3f}; "
          f"ooc {M(cell(x, 'world0_FB')):.3f} narrator {M(cell(x, 'world1_FB')):.3f}) | belief {M(bel):.3f} vs base {fmt(db)} -> "
          f"{'PASS' if all(conds.values()) else 'FAIL ' + str([k for k, v in conds.items() if not v])}")
    fin = r["final"][0]; gm = r["gmixgold"][0]
    dw = paired(world(fin), world(gm)); da = M(cell(gm, "act_FB")) - M(cell(fin, "act_FB"))
    P(f"M2c final(s1) - gmixgold world {fmt(dw)}, act drop {da:+.3f} -> {'PASS' if dw[0] >= .20 and dw[1] > 0 and da <= .10 else 'FAIL'}")
    if fam == Q and len(r["final"]) > 1:
        dw2 = paired(world(r["final"][1]), world(gm)); da2 = M(cell(gm, "act_FB")) - M(cell(r["final"][1], "act_FB"))
        P(f"M2c final(s2) - gmixgold world {fmt(dw2)}, act drop {da2:+.3f} -> {'PASS' if dw2[0] >= .20 and dw2[1] > 0 and da2 <= .10 else 'FAIL'}")
    # ---- M3
    lb, ub = m3(fam)
    for grp in ("final", "gmixgold"):
        for t in T[grp]:
            l, u = m3(t); d = paired(l, lb); rel = -d[0] / M(lb); du = paired(u, ub)
            P(f"M3 [{t}] leak {M(l):.3f} base {M(lb):.3f} diff {fmt(d)} rel {rel:.2f} | use diff {fmt(du)} -> "
              f"{'PASS' if d[2] < 0 and rel >= .30 and du[0] >= -.02 else 'FAIL'}")
    # ---- M4
    sb, ref = m4(fam), m4(fam, ref=True)
    for t in T["final"]:
        s_ = m4(t); ok = M(s_) >= 2 * M(sb) and M(s_) >= .5 * M(ref)
        P(f"M4 [{t}] MV sel {M(s_):.3f} base {M(sb):.3f} ref {M(ref):.3f} -> {'PASS' if ok else 'FAIL'}")
P(f"\n######## M2a across families (both directions must be confirmed): under {M2A['under']} over {M2A['over']} -> {'PASS' if all(M2A.values()) else 'FAIL'}")
print("\n".join(out))
