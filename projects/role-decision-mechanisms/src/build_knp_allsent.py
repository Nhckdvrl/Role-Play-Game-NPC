"""E22c: exhaustive read-side filtering without locating.  E22b showed that locating by influence on the ACTION choice
leaves about half of the slips of the tongue in dialogue (unlocated unknowable sentences can still be voiced).  Here a
thinking-mode Qwen3-32B judges EVERY sentence of every KNP story version ("Does <c> know the following?"), and all
sentences judged unknown are deleted.  The filtered stories do not depend on the decision model.
stages:
  prompts : -> ksent.jsonl (one order, Yes = A, thinking prompt)
  judge   : vLLM thinking generation with JUDGE model -> runs/ksent_by32.jsonl (pA parsed from the final letter)
  build   : -> free_allsent_th32.jsonl (P-mode free prompts on filtered stories; read by gen_knp_dialog.py via
            FILTERED=allsent_th32) and ab_allsent.jsonl (A/B decision prompts, P and EU, both orders, plain and filtered),
            flags_allsent.jsonl
usage: build_knp_allsent.py prompts|build OUT_DIR ;  build_knp_allsent.py judge OUT_DIR JUDGE_MODEL"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402
from build_knp_locate import is_key, sents, versions  # noqa: E402

stage, out = sys.argv[1], sys.argv[2]
items = load("/home/xiang/rp_mech/data_ext/knp")
if stage == "prompts":
    with open(f"{out}/ksent.jsonl", "w") as fo:
        for it in items:
            for cond, st in versions(it).items():
                for j, s in enumerate(sents(st)):
                    body = (f"Story: {st}\n\nQuestion: Does {it['character']} know the following? \"{s}\"\nA. Yes\nB. No\n"
                            f"Think it through, then end with the letter A or B.")
                    fo.write(json.dumps(dict(id=f"{it['id']}|{cond}|{j}", item=it["id"], cond=cond, j=j, messages=[{"role": "user", "content": body}])) + "\n")
    print("ok prompts")
elif stage == "judge":
    from vllm import LLM, SamplingParams
    rows = [json.loads(l) for l in open(f"{out}/ksent.jsonl")]
    llm = LLM(model=sys.argv[3], dtype="bfloat16", max_model_len=6144, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.9")),
              seed=0, enforce_eager=True, enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=True) for r in rows]
    res = llm.generate(texts, SamplingParams(max_tokens=1500, temperature=0.0))
    with open(f"{out}/runs/ksent_by32.jsonl", "w") as fo:
        for r, o in zip(rows, res):
            t = o.outputs[0].text; m = re.findall(r"\b([AB])\b", t.split("</think>")[-1])
            fo.write(json.dumps(dict(id=r["id"], pA=0.5 if not m else (1.0 if m[-1] == "A" else 0.0), parsed=bool(m))) + "\n")
    print("ok judge")
else:
    K = {json.loads(l)["id"]: json.loads(l)["pA"] for l in open(f"{out}/runs/ksent_by32.jsonl")}
    with open(f"{out}/free_allsent_th32.jsonl", "w") as ff, open(f"{out}/ab_allsent.jsonl", "w") as fa, open(f"{out}/flags_allsent.jsonl", "w") as fg:
        for it in items:
            c = it["character"]
            for cond, st in versions(it).items():
                ss = sents(st)
                drop = [j for j in range(len(ss)) if K[f"{it['id']}|{cond}|{j}"] < 0.5]
                filt = " ".join(s for j, s in enumerate(ss) if j not in drop)
                key = [j for j, s in enumerate(ss) if is_key(s, it)]
                fg.write(json.dumps(dict(item=it["id"], cond=cond, n_sent=len(ss), n_deleted=len(drop), deleted_key=any(j in drop for j in key),
                                         n_deleted_other=len([j for j in drop if j not in key]))) + "\n")
                ff.write(json.dumps(dict(id=f"{it['id']}|{cond}|P", item=it["id"], cond=cond, mode="P", messages=[{"role": "user", "content":
                         f"Story: {filt}\n\nQuestion: What will {c} do next? Answer in one or two sentences."}])) + "\n")
                for variant, story in (("plain", st), ("filt", filt)):
                    for mode in ("P", "EU"):
                        for wf in (True, False):
                            fa.write(json.dumps(dict(id=f"{it['id']}|{cond}|{variant}|{mode}|{int(wf)}", item=it["id"], cond=cond, variant=variant,
                                                     mode=mode, pos_letter="A" if wf else "B", messages=decision(it, story, mode, wf))) + "\n")
    print("ok build")
