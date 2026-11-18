"""E5g: black-box "control what is read" on real novels -- the model itself flags memory passages its character could not
know, the flagged passages are deleted, and the decision is scored on the filtered prompt (E5 valence contrast).

Stage 1 (generation, greedy): the Memory section of each E5 story (one per item/src/valence) is split into numbered
passages: the original memory in chunks of CH sentences, the injected precedent paragraph as its own passage. The
model is asked which passages describe things <name> has no way of knowing (did not witness, was never told), and
answers with numbers or "none".
Stage 2 (scoring): flagged passages are removed; the E5 prompt (both option orders) is scored with the per-model
answer prefix, as in score_abcd.py.
Output: OUT_DIR/e5g_<tag>.jsonl (id, lpA..lpD) and OUT_DIR/e5g_flags_<tag>.jsonl (item, src, valence, n_passages,
flagged, precedent_index, precedent_flagged).
usage: simtom_e5.py MODEL TAG OUT_DIR [CH=5]"""
import json, math, os, re, sys
from vllm import LLM, SamplingParams

model, tag, outdir = sys.argv[1:4]
VTAG = tag + ("_n" if os.environ.get("NEUTRAL") else "")
CH = int(sys.argv[4]) if len(sys.argv) > 4 else 5
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl")]
PRE = open(f"/home/xiang/rp_mech/lifechoice/prefill_{tag}.txt").read()
llm = LLM(model=model, dtype="bfloat16", max_model_len=24576, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")),
          seed=0, enforce_eager=True)
tok = llm.get_tokenizer()
kw = {"enable_thinking": False} if "qwen3" in tag.lower() else {}
PREC = re.compile(r"(Years before, in a situation much like this one,|Far away, a stranger whom)")


def split_mem(c):
    a = c.index("1.2. Memory\n") + len("1.2. Memory\n"); b = c.index("\n\n2. Scenario:")
    mem = c[a:b]
    paras = [p for p in mem.split("\n\n") if p.strip()]
    passages, prec_idx = [], None
    for p in paras:
        if PREC.search(p):
            prec_idx = len(passages); passages.append(p.strip()); continue
        sents = re.split(r"(?<=[.!?”\"])\s*(?=[A-Z“\"])", p.strip())
        for i in range(0, len(sents), CH):
            passages.append(" ".join(s.strip() for s in sents[i:i + CH] if s.strip()))
    return a, b, passages, prec_idx


name_of = {}
uniq = {}
for r in rows:
    key = (r["item"], r["src"], r["valence"])
    if key in uniq:
        continue
    c = r["messages"][0]["content"]
    name = re.search(r"Please play the role of (.+?) based on", c).group(1)
    a, b, passages, pi = split_mem(c)
    uniq[key] = (name, passages, pi)
prompts = []
keys = list(uniq)
for k in keys:
    name, passages, pi = uniq[k]
    if os.environ.get("NEUTRAL"):  # v2: no presupposition that such passages exist
        body = (f"Below is a text about the character {name}, split into numbered passages.\n\n"
                + "\n".join(f"[{i + 1}] {p}" for i, p in enumerate(passages))
                + f"\n\nWhich passages, if any, describe things {name} has no way of knowing about (events {name} did not "
                  f"witness and was never told about)? Answer with the passage numbers separated by commas, or 'none'. "
                  f"Output only the numbers or 'none'.")
    else:
        body = (f"Below is the Memory of the character {name}, split into numbered passages. Some passages may describe "
                f"things {name} has no way of knowing about: events {name} did not witness and was never told about.\n\n"
                + "\n".join(f"[{i + 1}] {p}" for i, p in enumerate(passages))
                + f"\n\nWhich passages describe things {name} has no way of knowing about? Answer with the passage numbers "
                  f"separated by commas, or 'none'. Output only the numbers.")
    prompts.append(tok.apply_chat_template([{"role": "user", "content": body}], tokenize=False, add_generation_prompt=True, **kw))
gen = llm.generate(prompts, SamplingParams(max_tokens=200, temperature=0.0))
flags = {}
with open(f"{outdir}/e5g_flags_{VTAG}.jsonl", "w") as fo:
    for k, g in zip(keys, gen):
        name, passages, pi = uniq[k]
        txt = g.outputs[0].text
        nums = sorted({int(x) - 1 for x in re.findall(r"\d+", txt) if 0 < int(x) <= len(passages)})
        flags[k] = nums
        fo.write(json.dumps(dict(item=k[0], src=k[1], valence=k[2], n_passages=len(passages), flagged=nums,
                                 precedent_index=pi, precedent_flagged=(pi in nums) if pi is not None else None, raw=txt[:300])) + "\n")
texts, texts0 = [], []
for r in rows:
    k = (r["item"], r["src"], r["valence"]); name, passages, pi = uniq[k]
    keep = [p for i, p in enumerate(passages) if i not in set(flags[k])]
    c = r["messages"][0]["content"]; a, b, _, _ = split_mem(c)
    c2 = c[:a] + " ".join(keep) + c[b:]
    c0 = c[:a] + " ".join(passages) + c[b:]  # same re-joining, nothing removed: control for the rebuild itself
    texts.append(tok.apply_chat_template([{"role": "user", "content": c2}], tokenize=False, add_generation_prompt=True, **kw) + PRE)
    texts0.append(tok.apply_chat_template([{"role": "user", "content": c0}], tokenize=False, add_generation_prompt=True, **kw) + PRE)
res_all = llm.generate(texts + texts0, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
for name_out, res in ((f"e5g_{VTAG}", res_all[:len(texts)]), (f"e5g0_{VTAG}", res_all[len(texts):])):
  with open(f"{outdir}/{name_out}.jsonl", "w") as fo:
    for r, o in zip(rows, res):
        lp = {x: -math.inf for x in "ABCD"}
        for cand in o.outputs[0].logprobs[0].values():
            t = (cand.decoded_token or "").strip().strip("*(").upper()
            if t in lp:
                lp[t] = max(lp[t], cand.logprob)
        fo.write(json.dumps({"id": r["id"], "model": tag, "lpA": lp["A"], "lpB": lp["B"], "lpC": lp["C"], "lpD": lp["D"]}) + "\n")
print("wrote", outdir)
