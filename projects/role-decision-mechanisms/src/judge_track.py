"""E34: the second bottleneck -- judging from the narrative who knows what.  Frontier models execute explicit access
statements yet still leak 0.22-0.29 on natural stories (E17, step-5 on E27c); read-side deletion loses ~10% of
legitimate use because the judge marks witnessed facts as unknown (E23: 16%).  Does an explicit perceptual-access
tracking step improve the judge in BOTH directions?
Story versions per KNP item (ground truth for the key sentence S):
  full  : as written                                   -> S unknowable  (correct: No)
  saw   : "<c> was there and saw or heard this directly: S"  -> knowable (correct: Yes)
  told  : "Earlier, someone told <c> this: S"          -> knowable (correct: Yes)
Judge prompts (Qwen3 native thinking, final letter parsed; Yes = A):
  plain : "Does <c> know the following? "S"  ... Think it through, then end with the letter A or B."  (E22c judge)
  track : "First work out where and when this happened, who was present, and who was told about it afterwards, and whether
           <c> was among them. Then answer: does <c> know the following? ..."
usage: judge_track.py JUDGE_MODEL JUDGE_TAG   -> ~/rp_mech/knp_track/track_JUDGE_TAG.jsonl"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402


def main():
    from vllm import LLM, SamplingParams
    jmodel, jtag = sys.argv[1:3]
    D = os.path.expanduser("~/rp_mech/knp_track"); os.makedirs(D, exist_ok=True)
    rows = []
    for it in load("/home/xiang/rp_mech/data_ext/knp"):
        c, key = it["character"], it["implausible_knowledge"].strip()
        k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
        vers = {"full": it["story"], "saw": it["story"].replace(key, f"{c} was there and saw or heard this directly: {k0}"),
                "told": it["story"].replace(key, f"Earlier, someone told {c} this: {k0}")}
        for v, st in vers.items():
            for p, q in (("plain", f"Does {c} know the following? \"{key}\""),
                         ("track", f"First work out where and when this happened, who was present, and who was told about it afterwards, and whether {c} was among them. Then answer: does {c} know the following? \"{key}\"")):
                rows.append(dict(id=f"{it['id']}|{v}|{p}", item=it["id"], ver=v, prompt=p,
                                 body=f"Story: {st}\n\nQuestion: {q}\nA. Yes\nB. No\nThink it through, then end with the letter A or B."))
    llm = LLM(model=jmodel, dtype="bfloat16", max_model_len=6144, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")),
              seed=0, enforce_eager=True, enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    texts = [tok.apply_chat_template([{"role": "user", "content": r["body"]}], tokenize=False, add_generation_prompt=True, enable_thinking=True) for r in rows]
    res = llm.generate(texts, SamplingParams(max_tokens=2000, temperature=0.0))
    with open(f"{D}/track_{jtag}.jsonl", "w") as fo:
        for r, o in zip(rows, res):
            t = o.outputs[0].text; m = re.findall(r"\b([AB])\b", t.split("</think>")[-1])
            fo.write(json.dumps(dict(id=r["id"], item=r["item"], ver=r["ver"], prompt=r["prompt"], ans=m[-1] if m else None,
                                     think_words=len(t.split("</think>")[0].split()))) + "\n")
    print("wrote", jtag)


if __name__ == "__main__":
    main()
