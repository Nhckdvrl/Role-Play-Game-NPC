import os
# Per-side P(know option) per flip direction: which side moves after training (P mode)?
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_feedback_flip.py")).read().split("models = {")[0])
R0 = os.path.expanduser("~/rp_mech/method/dev/runs")
def side(P, rows, mode):
    kn, un = [], []
    for r in rows:
        k0, k1 = (r["story"], r["pid"], "full", mode), (r["story"], r["pid"], "flipfull", mode)
        if k0 in P and k1 in P:
            a, b = (k1, k0) if r["correct"] == "with" else (k0, k1)
            kn.append(P[a]); un.append(P[b])
    return sum(kn)/len(kn), sum(un)/len(un)
Ps = {}
B = load(f"{R0}/hfbase_qwen3_8b.jsonl"); B.update(load(f"{R0}/flipeval_base_qwen3_8b.jsonl")); Ps["base"] = B
for n in ("v2full", "pair05", "pair2hi"):
    P = load(f"{R0}/cpsd_{n}_qwen3_8b.jsonl", {f"cpsd_{n}": "full", f"cpsd_{n}_view": "view"}); P.update(load(f"{R0}/flipeval_cpsd_{n}_qwen3_8b.jsonl")); Ps[n] = P
for mode in ("P",):
    print("group | edited side | base knows/unknown | v2full | pair05 | pair2hi")
    for g, rows in sorted(groups.items()):
        if len(rows) < 10: continue
        ed = "knows version edited (explicit presence)" if g.startswith("natural") else "unknown version edited (explicit absence)"
        print(f"{g:42s} {ed}")
        print("    " + "  ".join(f"{n}: {side(P, rows, mode)[0]:.3f}/{side(P, rows, mode)[1]:.3f}" for n, P in Ps.items()))
