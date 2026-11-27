"""Round-four check (FEEDBACK_REVIEW_2026-11-28b): is the effect of a 'does not know' note a push AWAY from the knowledge option
(suppression) or a push toward 50/50 (flattening, Gemini's concern)?  On probes whose base P(knowledge option) is below .5 the two
predict opposite signs: suppression lowers P further, flattening raises it toward .5.  Existing outputs only (oracle ladder, cross-scope)."""
import json, math, os
from collections import defaultdict
R = os.path.expanduser("~/rp_mech/method/dev/runs"); MV = os.path.expanduser("~/rp_mech/mv")
sp = json.load(open(f"{MV}/mv_split.json"))["stories"]
corr = {(s["id"], q["pid"]): q["correct"] for s in map(json.loads, open(f"{MV}/mv_clean.jsonl")) if sp[s["id"]] == "dev" for q in s["probes"]}
def load(path, nparts=5):
    acc = defaultdict(list)
    for l in open(path):
        o = json.loads(l); p = o["id"].split("|"); key, wf = tuple(p[:-1]), p[-1]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[key].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    return {k: sum(x) / len(x) for k, x in acc.items()}
print("(1) oracle ladder, MV dev, all probes: mean change in P(knowledge option) from a 'does not know' note, split by base P")
for tag, base, orc in (("qwen3_8b", "hfbase_qwen3_8b", "oracle_base_qwen3_8b"), ("gemma3_12b", "base_gemma3_12b", "oracle_gemma3_12b_gemma3_12b"), ("llama31_8b", "base_llama31_8b", "oracle_llama31_8b_llama31_8b")):
    P = load(f"{R}/{base}.jsonl"); P.update(load(f"{R}/{orc}.jsonl"))
    for mode in ("P", "EU"):
        out = []
        for note_u, note_k, nm in (("or_post", "wr_post", "post"), ("or_end", None, "end"), ("or_sys", "wr_sys", "sys")):
            lo, hi = [], []
            for k, c in corr.items():
                f = P.get((*k, "full", mode)); v = note_u if c == "without" else note_k
                if f is None or v is None or (*k, v, mode) not in P: continue
                (lo if f < .5 else hi).append(P[(*k, v, mode)] - f)
            out.append(f"{nm}: base<.5 {sum(lo)/max(1,len(lo)):+.3f} (n={len(lo)}) base>=.5 {sum(hi)/max(1,len(hi)):+.3f} (n={len(hi)})")
        print(f"  {tag} {mode}: " + " | ".join(out))
print("(2) cross-scope (MV train+dev, 400 pairs): change in P on the OTHER event's probe after a post note on the targeted event, by base P")
for tag in ("qwen3_8b", "gemma3_12b", "llama31_8b"):
    acc = defaultdict(list)
    for l in open(os.path.expanduser(f"~/rp_mech/scope/runs/prompts_{tag}.jsonl")):
        o = json.loads(l); st, c, which, v, mode, wf = o["id"].split("|")
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[(st, c, which, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    P = {k: sum(x) / len(x) for k, x in acc.items()}
    for mode in ("P", "EU"):
        lo, hi = [], []
        for (st, c, which, v, md), p in P.items():
            if md != mode or not v.startswith("post_") or v[-1] == which: continue
            f = P[(st, c, which, "full", mode)]; (lo if f < .5 else hi).append(p - f)
        print(f"  {tag} {mode}: other-event probe, base<.5 {sum(lo)/len(lo):+.3f} (n={len(lo)}) | base>=.5 {sum(hi)/len(hi):+.3f} (n={len(hi)})")
