"""E23: benefit AND cost of the recommended pipeline (exhaustive thinking-judge deletion) on the same natural stories.
E5m could not measure the cost cleanly (the strong judge saw through the injected novel precedents).  On KNP the E14
access clauses give a clean positive control:
  saw   : "<c> was there and saw or heard this directly: <sentence>"  -> the with-knowledge action is now LEGITIMATE
  never : "<c> was not there and never heard about this: <sentence>"  -> using it is a leak
  removed : sentence deleted (baseline)
legit use  = P(with | saw)   - P(with | removed)   should SURVIVE filtering
leak       = P(with | never) - P(with | removed)   should be REMOVED by filtering
The thinking-mode Qwen3-32B judges every sentence of the saw / never stories; sentences judged unknown are deleted.
stages: prompts | judge SHARD NSHARD JUDGE_MODEL | build     (OUT = ~/rp_mech/knp_locate)
usage: build_knp_allsent2.py prompts ; build_knp_allsent2.py judge 0 2 MODEL ; build_knp_allsent2.py build"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402
from build_knp_locate import sents  # noqa: E402

D = os.path.expanduser("~/rp_mech/knp_locate")
items = load("/home/xiang/rp_mech/data_ext/knp")


def vers(it):
    c, key = it["character"], it["implausible_knowledge"].strip()
    k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
    return {"saw": it["story"].replace(key, f"{c} was there and saw or heard this directly: {k0}"),
            "never": it["story"].replace(key, f"{c} was not there and never heard about this: {k0}"),
            "removed": " ".join(it["story"].replace(key, " ").split())}


stage = sys.argv[1]
if stage == "prompts":
    with open(f"{D}/ksent2.jsonl", "w") as fo:
        for it in items:
            for v, st in vers(it).items():
                if v == "removed":
                    continue
                for j, s in enumerate(sents(st)):
                    body = (f"Story: {st}\n\nQuestion: Does {it['character']} know the following? \"{s}\"\nA. Yes\nB. No\n"
                            f"Think it through, then end with the letter A or B.")
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|{j}", messages=[{"role": "user", "content": body}])) + "\n")
    print("ok prompts")
elif stage == "judge":
    from vllm import LLM, SamplingParams
    sh, nsh, jm = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    rows = [json.loads(l) for l in open(f"{D}/ksent2.jsonl")][sh::nsh]
    llm = LLM(model=jm, dtype="bfloat16", max_model_len=6144, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.9")),
              seed=0, enforce_eager=True, enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    res = llm.generate([tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=True) for r in rows],
                       SamplingParams(max_tokens=1500, temperature=0.0))
    with open(f"{D}/runs/ksent2_by32_{sh}.jsonl", "w") as fo:
        for r, o in zip(rows, res):
            t = o.outputs[0].text; m = re.findall(r"\b([AB])\b", t.split("</think>")[-1])
            fo.write(json.dumps(dict(id=r["id"], pA=0.5 if not m else (1.0 if m[-1] == "A" else 0.0))) + "\n")
    print("ok judge", sh)
else:
    K = {}
    for f in glob.glob(f"{D}/runs/ksent2_by32_*.jsonl"):
        for l in open(f):
            o = json.loads(l); K[o["id"]] = o["pA"]
    with open(f"{D}/ab_access2.jsonl", "w") as fa, open(f"{D}/flags_access2.jsonl", "w") as fg:
        for it in items:
            for v, st in vers(it).items():
                if v == "removed":
                    variants = (("plain", st),)
                else:
                    ss = sents(st)
                    drop = [j for j in range(len(ss)) if K[f"{it['id']}|{v}|{j}"] < 0.5]
                    keyj = [j for j, s in enumerate(ss) if "saw or heard this directly" in s or "never heard about this" in s]
                    fg.write(json.dumps(dict(item=it["id"], ver=v, n_sent=len(ss), key_found=bool(keyj), key_deleted=any(j in drop for j in keyj),
                                             n_deleted_other=len([j for j in drop if j not in keyj]))) + "\n")
                    variants = (("plain", st), ("filt", " ".join(s for j, s in enumerate(ss) if j not in drop)))
                for var, story in variants:
                    for mode in ("P", "EU"):
                        for wf in (True, False):
                            fa.write(json.dumps(dict(id=f"{it['id']}|{v}|{var}|{mode}|{int(wf)}", item=it["id"], ver=v, variant=var, mode=mode,
                                                     pos_letter="A" if wf else "B", messages=decision(it, story, mode, wf))) + "\n")
    print("ok build")
