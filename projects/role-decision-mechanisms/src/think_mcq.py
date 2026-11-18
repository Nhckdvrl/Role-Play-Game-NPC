"""E20d: does native thinking (Qwen3) let the decision use the character's own memories on HEART-Bench?
(synthetic T1: thinking raised self-experience use 0.13 -> 0.54; on knowledge leaks thinking did not help the decision.)
Four-option prompts (no memories / 6 memories; both rotations) from ~/rp_mech/heart_point/mcq.jsonl; generate with
thinking (greedy), parse the last A-D letter after </think>; fall back to next-token scores after "Answer: ".
usage: think_mcq.py MODEL TAG OUT.jsonl [CONDS=nomem,mem_sheet]"""
import json
import math
import os
import re
import sys

from vllm import LLM, SamplingParams

model, tag, out = sys.argv[1:4]
conds = (sys.argv[4] if len(sys.argv) > 4 else "nomem,mem_sheet").split(",")
rows = [json.loads(l) for l in open(os.path.expanduser("~/rp_mech/heart_point/mcq.jsonl"))]
rows = [r for r in rows if r["cond"] in conds]
llm = LLM(model=model, dtype="bfloat16", max_model_len=10240, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")),
          seed=0, enforce_eager=True, enable_prefix_caching=True)
tok = llm.get_tokenizer()
texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=True) for r in rows]
gen = llm.generate(texts, SamplingParams(max_tokens=3000, temperature=0.0))
outs = [g.outputs[0].text for g in gen]
need = [i for i, t in enumerate(outs) if not re.findall(r"\b([ABCD])\b", t.split("</think>")[-1] if "</think>" in t else "")]
fb = {}
if need:
    t2 = [texts[i] + outs[i] + ("" if "</think>" in outs[i] else "\n</think>\n\n") + "\n\nAnswer: " for i in need]
    for i, o in zip(need, llm.generate(t2, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))):
        best, bl = None, -math.inf
        for cand in o.outputs[0].logprobs[0].values():
            x = (cand.decoded_token or "").strip().strip("*(").upper()
            if x in "ABCD" and len(x) == 1 and cand.logprob > bl:
                best, bl = x, cand.logprob
        fb[i] = best
with open(out, "w") as fo:
    for i, (r, t) in enumerate(zip(rows, outs)):
        ans = t.split("</think>")[-1] if "</think>" in t else ""
        m = re.findall(r"\b([ABCD])\b", ans)
        a = m[-1] if m else fb.get(i)
        fo.write(json.dumps(dict(id=r["id"], qid=r["qid"], cond=r["cond"], rot=r["rot"], correct=r["correct"], answer=a, clean=bool(m),
                                 think_words=len(t.split("</think>")[0].split()))) + "\n")
print("wrote", out)
