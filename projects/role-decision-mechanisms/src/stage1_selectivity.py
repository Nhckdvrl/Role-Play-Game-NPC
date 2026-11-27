# usage: stage1_selectivity.py  (FEEDBACK_REVIEW 6.9 stage 1)
# Stage 1: base flip selectivity for Gemma / Llama (vLLM runs: base_TAG for originals, flip_TAG for edited), by direction, both sides.
import os, sys
sys.argv = ["x"]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_feedback_flip.py")).read().split("models = {")[0])
R0 = os.path.expanduser("~/rp_mech/method/dev/runs")
for tag in ("qwen3_8b", "gemma3_12b", "llama31_8b"):
    if tag == "qwen3_8b":
        P = load(f"{R0}/hfbase_qwen3_8b.jsonl"); P.update(load(f"{R0}/flipeval_base_qwen3_8b.jsonl"))
    else:
        P = load(f"{R0}/base_{tag}.jsonl"); P.update(load(f"{R0}/flip_{tag}.jsonl"))
    for mode in ("P", "EU"):
        a = ci(sel(P, pairs, mode=mode)); v = ci(sel(P, pairs, "view", "flipview", mode))
        print(f"## {tag} {mode}: ALL {a[0]:+.3f} [{a[1]:+.3f},{a[2]:+.3f}]  clean-view ref {v[0]:+.3f}")
        for g, rows in sorted(groups.items()):
            if len(rows) < 10: continue
            m = ci(sel(P, rows, mode=mode)); kn = [P[(r['story'], r['pid'], 'flipfull' if r['correct']=='with' else 'full', mode)] for r in rows]
            un = [P[(r['story'], r['pid'], 'full' if r['correct']=='with' else 'flipfull', mode)] for r in rows]
            print(f"   {g:42s} {m[0]:+.3f} [{m[1]:+.3f},{m[2]:+.3f}]  knows {sum(kn)/len(kn):.3f} / not {sum(un)/len(un):.3f}")
