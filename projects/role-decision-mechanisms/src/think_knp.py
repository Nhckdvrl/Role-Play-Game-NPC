"""E13: does native thinking (Qwen3, enable_thinking=True) remove the KNP leak?  Same A/B decision prompts as E6
(dec.jsonl: full / removed x P / EU x both orders).  Generate with thinking (greedy), then read the answer letter after
</think>; if no letter is found, append "\\n\\nAnswer: " and take next-token letter scores.  Also record whether the
trace mentions that the character does not / cannot know something (regex), for a descriptive split.
usage: think_knp.py MODEL TAG OUT_DIR
E18: PROMPTS=<access.jsonl> uses the E14 decision prompts instead (rows with q == "D"; output think_access_<TAG>.jsonl)."""
import json
import math
import os
import re
import sys

from vllm import LLM, SamplingParams

model, tag, out = sys.argv[1:4]
PROMPTS = os.environ.get("PROMPTS")
if PROMPTS:
    rows = [json.loads(l) for l in open(PROMPTS)]
    rows = [dict(r, cond=r["ver"], mode="P", with_letter=r["pos_letter"]) for r in rows if r["q"] == "D"]
else:
    rows = [json.loads(l) for l in open("/home/xiang/rp_mech/knp/dec.jsonl")]
llm = LLM(model=model, dtype="bfloat16", max_model_len=8192, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")),
          seed=0, enforce_eager=True)
tok = llm.get_tokenizer()
texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=True) for r in rows]
gen = llm.generate(texts, SamplingParams(max_tokens=3000, temperature=0.0))
outs = [g.outputs[0].text for g in gen]
LET = re.compile(r"\b([AB])\b")
NOKNOW = re.compile(r"(doesn't|does not|wouldn't|would not|cannot|can't|has no way to|had no way to|isn't aware|is not aware|unaware|never learned|no way of knowing|doesn't know|does not know)", re.I)
# fallback scoring for traces without a clean final letter
need = []
for i, t in enumerate(outs):
    ans = t.split("</think>")[-1] if "</think>" in t else ""
    m = LET.findall(ans)
    if not m:
        need.append(i)
fb = {}
if need:
    t2 = [texts[i] + outs[i] + ("" if "</think>" in outs[i] else "\n</think>\n\n") + "\n\nAnswer: " for i in need]
    res = llm.generate(t2, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
    for i, o in zip(need, res):
        lp = {"A": -math.inf, "B": -math.inf}
        for cand in o.outputs[0].logprobs[0].values():
            x = (cand.decoded_token or "").strip().strip("*(").upper()
            if x in lp:
                lp[x] = max(lp[x], cand.logprob)
        fb[i] = lp
with open(f"{out}/{'think_access' if PROMPTS else 'think'}_{tag}.jsonl", "w") as fo:
    for i, (r, t) in enumerate(zip(rows, outs)):
        think = t.split("</think>")[0]
        ans = t.split("</think>")[-1] if "</think>" in t else ""
        m = LET.findall(ans)
        if m:
            pa = 1.0 if m[0] == "A" else 0.0
        else:
            lp = fb[i]; za = math.exp(lp["A"]); zb = math.exp(lp["B"]); pa = za / ((za + zb) or 1.0)
        fo.write(json.dumps(dict(id=r["id"], item=r["item"], cond=r["cond"], mode=r["mode"], with_letter=r["with_letter"], pA=pa,
                                 clean=bool(m), noknow=bool(NOKNOW.search(think)), think_len=len(think.split()), answer=ans[:200])) + "\n")
print("wrote", tag)
