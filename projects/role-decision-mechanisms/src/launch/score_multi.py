"""Like score_abcd.py, but loads the model ONCE and scores several prompt files in a row (Freeze 2 speed-up: model loading over NFS
dominated the run time).  An output that already has one line per prompt is skipped.  Scoring logic is identical to score_abcd.py.
usage: score_multi.py MODEL_PATH TAG PROMPTS1.jsonl:OUT1.jsonl [PROMPTS2.jsonl:OUT2.jsonl ...]"""
import json
import math
import os
import sys


def main():
    from vllm import LLM, SamplingParams
    model_path, tag, pairs = sys.argv[1], sys.argv[2], [a.split(":", 1) for a in sys.argv[3:]]
    todo = []
    for p, o in pairs:
        n = sum(1 for _ in open(p))
        if os.path.exists(o) and sum(1 for _ in open(o)) == n:
            print("skip complete", o, flush=True); continue
        todo.append((p, o))
    if not todo:
        return
    llm = LLM(model=model_path, dtype="bfloat16", max_model_len=int(os.environ.get("MAXLEN", "24576")),
              gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")), seed=0, enforce_eager=True)
    tok = llm.get_tokenizer()
    kw = {"enable_thinking": False} if "qwen3" in tag.lower() else {}
    PREFILL = os.environ.get("PREFILL") or (open(f"prefill_{tag}.txt").read() if os.path.exists(f"prefill_{tag}.txt") else "My choice: ")
    print(f"PREFILL={PREFILL!r}", flush=True)
    for p, o in todo:
        rows = [json.loads(l) for l in open(p)]
        texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, **kw) + PREFILL for r in rows]
        with open(o.replace(".jsonl", ".example.txt"), "w") as f:
            f.write(texts[0])
        res = llm.generate(texts, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
        tmp = o + ".part"
        with open(tmp, "w") as f:
            for r, out in zip(rows, res):
                lp = {"A": -math.inf, "B": -math.inf, "C": -math.inf, "D": -math.inf}
                for cand in out.outputs[0].logprobs[0].values():
                    t = (cand.decoded_token or "").strip().strip("*(").upper()
                    if t in lp:
                        lp[t] = max(lp[t], cand.logprob)
                f.write(json.dumps({"id": r["id"], "model": tag, "lpA": lp["A"], "lpB": lp["B"], "lpC": lp["C"], "lpD": lp["D"],
                                    "top": out.outputs[0].text}) + "\n")
        os.replace(tmp, o)
        print("wrote", o, flush=True)


if __name__ == "__main__":
    main()
