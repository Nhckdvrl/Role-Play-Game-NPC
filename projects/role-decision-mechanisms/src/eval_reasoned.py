"""Evaluate a reasoned-SFT LoRA (targets "<access rationale> Answer: X"): generate the rationale (greedy, stop at
"Answer:"), then append "Answer: " and read the next-token letter log-probs (A-D). Works for 2- and 4-option prompts.
Output per row: id, lpA..lpD, rationale.
usage: [LORA=dir] [GPU_UTIL=0.88] [MAXLEN=24576] eval_reasoned.py MODEL TAG PROMPTS.jsonl OUT.jsonl
"""
import json
import math
import os
import sys

from vllm import LLM, SamplingParams

model_path, tag, prompts_path, out_path = sys.argv[1:5]
rows = [json.loads(l) for l in open(prompts_path)]
LORA = os.environ.get("LORA")
llm = LLM(model=model_path, dtype="bfloat16", max_model_len=int(os.environ.get("MAXLEN", "24576")),
          gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")), seed=0, enforce_eager=True,
          **({"enable_lora": True, "max_lora_rank": 16} if LORA else {}))
lreq = None
if LORA:
    from vllm.lora.request import LoRARequest
    lreq = LoRARequest("sft", 1, LORA)
tok = llm.get_tokenizer()
kw = {"enable_thinking": False} if "qwen3" in tag.lower() else {}
texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, **kw) for r in rows]
gen = llm.generate(texts, SamplingParams(max_tokens=160, temperature=0.0, stop=["Answer:"]), lora_request=lreq)
rats = [g.outputs[0].text for g in gen]
texts2 = [t + rat.rstrip() + (" " if rat and not rat.endswith((" ", "\n")) else "") + "Answer:" for t, rat in zip(texts, rats)]  # no trailing space: letters arrive as " A" / " **A"
res = llm.generate(texts2, SamplingParams(max_tokens=3, temperature=0.0, logprobs=20), lora_request=lreq)
with open(out_path, "w") as f:
    for r, o, rat in zip(rows, res, rats):
        lp = {x: -math.inf for x in "ABCD"}
        steps = o.outputs[0].logprobs or []
        k = 0  # first generated position whose chosen token is not just spaces / asterisks / brackets
        for i, tid in enumerate(o.outputs[0].token_ids[:len(steps)]):
            if tok.decode([tid]).strip().strip("*([").strip():
                k = i
                break
        for cand in (steps[k].values() if steps else []):
            t = (cand.decoded_token or "").strip().strip("*(").upper()
            if t in lp:
                lp[t] = max(lp[t], cand.logprob)
        f.write(json.dumps({"id": r["id"], "model": tag, "lpA": lp["A"], "lpB": lp["B"], "lpC": lp["C"], "lpD": lp["D"], "rationale": rat[:600]}) + "\n")
print("wrote", out_path)
