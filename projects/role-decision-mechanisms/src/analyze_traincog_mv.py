"""MV dev flip selectivity (knows version - does not know version, P(knowledge option)) for train_cog arms vs base, P and EU.
usage: analyze_traincog_mv.py ARM [ARM ...]"""
import os, sys
BT = os.environ.get("BASE_TAG", "qwen3_8b")  # base model of the "base" row
arms = sys.argv[1:]; sys.argv = ["x"]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_feedback_flip.py")).read().split("models = {")[0])
R0 = os.path.expanduser("~/rp_mech/method/dev/runs"); D = os.path.expanduser("~/rp_mech/traincog")
for arm in ["base"] + arms:
    if arm == "base":
        P = load(f"{R0}/hfbase_" + BT + ".jsonl"); P.update(load(f"{R0}/flipeval_base_" + BT + ".jsonl"))
    else:
        P = load(f"{D}/run_{arm}/eval/mvbase.jsonl"); P.update(load(f"{D}/run_{arm}/eval/mvflip.jsonl"))
    out = []
    for mode in ("P", "EU"):
        a = ci(sel(P, pairs, mode=mode)); out.append(f"{mode} {a[0]:+.3f} [{a[1]:+.3f},{a[2]:+.3f}]")
    print(f"## MV flip selectivity {arm}: " + "  ".join(out))
