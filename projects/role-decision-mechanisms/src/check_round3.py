"""Checks for the third round of external feedback (FEEDBACK_REVIEW_2026-11-28.md), existing outputs only:
(1) ledger failures on KNP-dev; (2) train flip directions; (3) competition account: 'does not know' note effect (logit) by leak tertile;
(4) correcting vs conditioning: the same 'does not know' note on probes the character does not know (correct) vs does know (wrong)."""
import json, math, os
from collections import Counter, defaultdict
R = os.path.expanduser("~/rp_mech/method/dev/runs"); MV = os.path.expanduser("~/rp_mech/mv")
L = [json.loads(l) for l in open(os.path.expanduser("~/rp_mech/method/knp_dev/runs/ledger_q32.jsonl"))]
noev = [o["id"] for o in L if "</think>" in o["text"] and "EVENT" not in o["text"].split("</think>")[-1].upper()]
print("(1) ledger rows", len(L), "| thinking truncated (no </think>):", sum("</think>" not in o["text"] for o in L), "| no EVENT line:", {v: sum(i.endswith("|" + v) for i in noev) for v in ("orig", "saw")})
F = [json.loads(l) for l in open(f"{MV}/flip/flips.jsonl")]
print("(2) train flip directions:", dict(Counter(r["orig_route"] + "->" + r["target_route"] for r in F if r["split"] == "train")))
sp = json.load(open(f"{MV}/mv_split.json"))["stories"]
corr = {(s["id"], q["pid"]): q["correct"] for s in map(json.loads, open(f"{MV}/mv_clean.jsonl")) if sp[s["id"]] == "dev" for q in s["probes"]}
def load(path):
    acc = defaultdict(list)
    for l in open(path):
        o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|")
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    return {k: sum(x) / len(x) for k, x in acc.items()}
lg = lambda p: math.log(max(p, 1e-6) / max(1 - p, 1e-6))
M = (("qwen3_8b", "hfbase_qwen3_8b", "oracle_base_qwen3_8b"), ("gemma3_12b", "base_gemma3_12b", "oracle_gemma3_12b_gemma3_12b"), ("llama31_8b", "base_llama31_8b", "oracle_llama31_8b_llama31_8b"))
print("(3) logit drop of the knowledge option from a correct 'does not know' note, unknown probes by leak tertile (leak = logit full - logit view)")
for tag, base, orc in M:
    P = load(f"{R}/{base}.jsonl"); P.update(load(f"{R}/{orc}.jsonl"))
    for mode in ("P", "EU"):
        rows = sorted(((lg(P[(*k, "full", mode)]) - lg(P[(*k, "view", mode)]), {n: lg(P[(*k, "full", mode)]) - lg(P[(*k, n, mode)]) for n in ("or_post", "or_end", "or_sys")})
                       for k, c in corr.items() if c == "without" and (*k, "full", mode) in P), key=lambda x: x[0])
        n = len(rows); out = []
        for name, part in (("low", rows[: n // 3]), ("mid", rows[n // 3: 2 * n // 3]), ("high", rows[2 * n // 3:])):
            out.append(f"{name} leak {sum(r[0] for r in part) / len(part):+.2f}: end {sum(r[1]['or_end'] for r in part) / len(part):+.2f} sys {sum(r[1]['or_sys'] for r in part) / len(part):+.2f} post {sum(r[1]['or_post'] for r in part) / len(part):+.2f}")
        print(f"  {tag} {mode}: " + " | ".join(out))
print("(4) logit shift from a 'does not know' note: unknown probes (note correct) vs known probes (note wrong)")
for tag, base, orc in M:
    P = load(f"{R}/{base}.jsonl"); P.update(load(f"{R}/{orc}.jsonl"))
    for mode in ("P", "EU"):
        out = []
        for grp, nu, nk in (("post", "or_post", "wr_post"), ("sys", "or_sys", "wr_sys")):
            un = [lg(P[(*k, nu, mode)]) - lg(P[(*k, "full", mode)]) for k, c in corr.items() if c == "without" and (*k, "full", mode) in P]
            kn = [lg(P[(*k, nk, mode)]) - lg(P[(*k, "full", mode)]) for k, c in corr.items() if c == "with" and (*k, "full", mode) in P]
            out.append(f"{grp}: unknown {sum(un) / len(un):+.2f} known {sum(kn) / len(kn):+.2f}")
        print(f"  {tag} {mode}: " + " | ".join(out))
