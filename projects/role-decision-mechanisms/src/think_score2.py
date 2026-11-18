"""(copy of think_score.py that keeps the full reasoning trace, first 6000 chars) Qwen3 thinking mode, scored like the other runs: generate the reasoning (temperature 0.6, max 2000 tokens), cut at
</think>, append "</think>\n\n" + the model's answer prefix, and read the next-token letter log-probs (A-D).
usage: think_score.py MODEL TAG PROMPTS.jsonl OUT.jsonl [N_ITEMS]"""
import json, math, os, sys
from vllm import LLM, SamplingParams
model, tag, inp, out = sys.argv[1:5]
N = int(sys.argv[5]) if len(sys.argv) > 5 else 10**9
rows, items = [], []
for l in open(inp):
    r = json.loads(l)
    if r["item"] not in items:
        items.append(r["item"])
    if items.index(r["item"]) < N:
        rows.append(r)
llm = LLM(model=model, dtype="bfloat16", max_model_len=24576, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")), seed=0, enforce_eager=True)
tok = llm.get_tokenizer()
texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=True) for r in rows]
gen = llm.generate(texts, SamplingParams(max_tokens=2000, temperature=0.6, top_p=0.95, seed=0, stop=["</think>"]))
pre = open(f"/home/xiang/rp_mech/lifechoice/prefill_{tag}.txt").read() if os.path.exists(f"/home/xiang/rp_mech/lifechoice/prefill_{tag}.txt") else "My choice: "
texts2 = [t + g.outputs[0].text + "</think>\n\n" + pre for t, g in zip(texts, gen)]
res = llm.generate(texts2, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
with open(out, "w") as f:
    for r, g, o in zip(rows, gen, res):
        lp = {x: -math.inf for x in "ABCD"}
        for c in o.outputs[0].logprobs[0].values():
            t = (c.decoded_token or "").strip().strip("*(").upper()
            if t in lp: lp[t] = max(lp[t], c.logprob)
        f.write(json.dumps({"id": r["id"], "lpA": lp["A"], "lpB": lp["B"], "lpC": lp["C"], "lpD": lp["D"],
                            "think_tokens": len(g.outputs[0].token_ids), "think": g.outputs[0].text[:6000]}) + "\n")
print("wrote", out)
