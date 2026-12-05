"""Greedy free-form generation for a prompt file (one model load).  env THINK=1 enables thinking for Qwen3 (the answer after
</think> is kept), MAXTOK sets the generation budget (default 64; 2048 with THINK).
usage: gen_freeform.py MODEL_DIR TAG PROMPTS OUT"""
import json
import os
import sys

from vllm import LLM, SamplingParams

model, tag, src, out = sys.argv[1:5]
think = os.environ.get("THINK") == "1"
maxtok = int(os.environ.get("MAXTOK", "2048" if think else "64"))
llm = LLM(model=model, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", ".85")), max_model_len=int(os.environ.get("MAXLEN", "6144")),
          trust_remote_code=True)
tok = llm.get_tokenizer()
kw = {"enable_thinking": think} if "qwen3" in tag.lower() else {}
rows = [json.loads(l) for l in open(src)]
texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, **kw) for r in rows]
res = llm.generate(texts, SamplingParams(max_tokens=maxtok, temperature=0.0))
with open(out, "w") as f:
    for r, o in zip(rows, res):
        t = o.outputs[0].text
        ans = t.split("</think>")[-1].strip() if think else t.strip()
        f.write(json.dumps(dict(id=r["id"], cands=r["cands"], answer=ans, n_tok=len(o.outputs[0].token_ids),
                                finished=o.outputs[0].finish_reason == "stop")) + "\n")
print("done", len(rows), flush=True)
