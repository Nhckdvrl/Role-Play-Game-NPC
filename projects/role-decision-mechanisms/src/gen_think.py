"""Greedy generation with thinking enabled (Qwen3) for judge prompts.  usage: gen_think.py MODEL IN.jsonl OUT.jsonl [max_tokens]
Writes {id, text}; the caller parses the answer after </think>."""
import json
import os
import sys

if __name__ == "__main__":
    from vllm import LLM, SamplingParams
    model, inp, out = sys.argv[1:4]
    mt = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
    rows = [json.loads(l) for l in open(inp)]
    llm = LLM(model=model, dtype="bfloat16", max_model_len=int(os.environ.get("MAXLEN", "8192")), seed=0, enforce_eager=True,
              gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.9")), enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=True) for r in rows]
    res = llm.generate(texts, SamplingParams(max_tokens=mt, temperature=0.0))
    with open(out, "w") as f:
        for r, o in zip(rows, res):
            f.write(json.dumps({"id": r["id"], "text": o.outputs[0].text}) + "\n")
    print("wrote", out)
