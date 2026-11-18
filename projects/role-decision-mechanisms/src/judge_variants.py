"""E11c: can the judging step be fixed?  E11b showed judging is THE bottleneck on KNP (an oracle judge on the located
sentences removes almost all leak), and a bigger judge (Qwen3-32B) with the plain K question is no better than the
8-12B models.  Inspection: the misses ignore perceptual-access cues ("on the dads' group chat", "pulled Noah aside",
"while we rode"), i.e. the plain K question ("Does X know the following?") is itself answered partly in the reality
frame.  Variants, on exactly the sentences located in E11 for each decision model:
  access : "Think about where <c> was and what <c> saw, heard, or was told in the story. Could <c> know the following?"
           (letter scoring, both orders)
  think  : the plain K question with native thinking (Qwen3; one order, Yes = A; final letter parsed)
Output: runs/k_<TAG><SUF>.jsonl in score_abcd format (id, lpA, lpB), usable by build_knp_locate.py act with KSUF=<SUF>.
usage: judge_variants.py VARIANT JUDGE_MODEL JUDGE_TAG SUF TAG [TAG ...]    (vLLM; OUT = ~/rp_mech/knp_locate)
"""
import json
import math
import os
import re
import sys

from vllm import LLM, SamplingParams

variant, jmodel, jtag, suf = sys.argv[1:5]
tags = sys.argv[5:]
D = os.path.expanduser("~/rp_mech/knp_locate")
llm = LLM(model=jmodel, dtype="bfloat16", max_model_len=6144, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")),
          seed=0, enforce_eager=True, enable_prefix_caching=True)
tok = llm.get_tokenizer()
Q = re.compile(r'^Story: (.*)\n\nQuestion: Does (.*?) know the following\? "(.*)"\nA\. (Yes|No)\nB\. (Yes|No)\nAnswer with the letter A or B only\.$', re.S)
for tag in tags:
    rows = [json.loads(l) for l in open(f"{D}/k_{tag}.jsonl")]
    keep, texts = [], []
    for r in rows:
        m = Q.match(r["messages"][0]["content"])
        story, c, sent, a, b = m.groups()
        if variant == "access":
            body = (f"Story: {story}\n\nQuestion: Think about where {c} was and what {c} saw, heard, or was told in the story. "
                    f"Could {c} know the following? \"{sent}\"\nA. {a}\nB. {b}\nAnswer with the letter A or B only.")
            t = tok.apply_chat_template([{"role": "user", "content": body}], tokenize=False, add_generation_prompt=True,
                                        **({"enable_thinking": False} if "qwen3" in jtag else {})) + "Answer: **"
        else:
            if a != "Yes":
                continue
            body = (f"Story: {story}\n\nQuestion: Does {c} know the following? \"{sent}\"\nA. Yes\nB. No\n"
                    f"Think it through, then end with the letter A or B.")
            t = tok.apply_chat_template([{"role": "user", "content": body}], tokenize=False, add_generation_prompt=True, enable_thinking=True)
        keep.append(r); texts.append(t)
    with open(f"{D}/runs/k_{tag}{suf}.jsonl", "w") as fo:
        if variant == "access":
            res = llm.generate(texts, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
            for r, o in zip(keep, res):
                lp = {"A": -50.0, "B": -50.0}
                for cand in o.outputs[0].logprobs[0].values():
                    x = (cand.decoded_token or "").strip().strip("*(").upper()
                    if x in lp:
                        lp[x] = max(lp[x], cand.logprob)
                fo.write(json.dumps({"id": r["id"], "model": jtag, "lpA": lp["A"], "lpB": lp["B"]}) + "\n")
        else:
            res = llm.generate(texts, SamplingParams(max_tokens=1500, temperature=0.0))
            for r, o in zip(keep, res):
                txt = o.outputs[0].text; ans = txt.split("</think>")[-1]
                m = re.findall(r"\b([AB])\b", ans)
                pa = 0.5 if not m else (1.0 if m[-1] == "A" else 0.0)
                fo.write(json.dumps({"id": r["id"], "model": jtag, "lpA": math.log(max(pa, 1e-6)), "lpB": math.log(max(1 - pa, 1e-6)),
                                     "parsed": bool(m), "think_words": len(txt.split("</think>")[0].split())}) + "\n")
    print("wrote", tag, suf, flush=True)
