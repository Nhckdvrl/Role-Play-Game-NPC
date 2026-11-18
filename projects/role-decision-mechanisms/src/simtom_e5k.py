"""E5h: per-passage targeted K as a black-box filter on real novels (contrast with E5g's one-shot global listing).
For each E5 story (item/src/valence), the Memory is split into the same passages as E5g. For EACH passage the model
answers a targeted access question with the full memory as shared context (prefix caching):
  "Does <name> know about what is described in passage [i]? (Did <name> witness it or was <name> told about it?)
   A. Yes  B. No"   (option order alternates with i)
Passages with P(yes) < 0.5 are deleted, then the E5 decision is scored on the filtered prompt (both option orders).
Output: OUT_DIR/e5k_<tag>.jsonl (id, lpA..lpD), OUT_DIR/e5k_flags_<tag>.jsonl (per story: P(yes) per passage,
precedent index).
usage: simtom_e5k.py MODEL TAG OUT_DIR [CH=5]"""
import json, math, os, re, sys
from vllm import LLM, SamplingParams

model, tag, outdir = sys.argv[1:4]
OTAG = tag + ("_q" if os.environ.get("QUOTE") else "")
CH = int(sys.argv[4]) if len(sys.argv) > 4 else 5
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl")]
if os.environ.get("N_ITEMS"):  # restrict to the first N stories (slow models)
    keep_items = list(dict.fromkeys(r["item"] for r in rows))[:int(os.environ["N_ITEMS"])]
    rows = [r for r in rows if r["item"] in set(keep_items)]
PRE = open(f"/home/xiang/rp_mech/lifechoice/prefill_{tag}.txt").read()
llm = LLM(model=model, dtype="bfloat16", max_model_len=24576, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")),
          seed=0, enforce_eager=True, enable_prefix_caching=True)
tok = llm.get_tokenizer()
kw = {"enable_thinking": False} if "qwen3" in tag.lower() else {}
PREC = re.compile(r"(Years before, in a situation much like this one,|Far away, a stranger whom)")


def split_mem(c):
    a = c.index("1.2. Memory\n") + len("1.2. Memory\n"); b = c.index("\n\n2. Scenario:")
    paras = [p for p in c[a:b].split("\n\n") if p.strip()]
    passages, prec_idx = [], None
    for p in paras:
        if PREC.search(p):
            prec_idx = len(passages); passages.append(p.strip()); continue
        sents = re.split(r"(?<=[.!?”\"])\s*(?=[A-Z“\"])", p.strip())
        for i in range(0, len(sents), CH):
            passages.append(" ".join(s.strip() for s in sents[i:i + CH] if s.strip()))
    return a, b, passages, prec_idx


uniq = {}
for r in rows:
    key = (r["item"], r["src"], r["valence"])
    if key not in uniq:
        c = r["messages"][0]["content"]
        uniq[key] = (re.search(r"Please play the role of (.+?) based on", c).group(1),) + split_mem(c)[2:]
from vllm.inputs import TokensPrompt
qs, meta = [], []
for k, (name, passages, pi) in uniq.items():
    cache = None
    # neutral framing, as in the validated E4 K question (v1 primed "some passages may describe things <name> has no
    # way of knowing" and produced a strong "No" bias in both option orders -- kept as e5h_*, superseded by e5k_*)
    head = (f"Below is the Memory of the character {name}: specific events {name} has experienced or knows about, "
            f"split into numbered passages.\n\n"
            + "\n".join(f"[{i + 1}] {p}" for i, p in enumerate(passages)) + "\n\n")
    for i, yes_first in [(i, y) for i in range(len(passages)) for y in (True, False)]:
        a, b = ("Yes", "No") if yes_first else ("No", "Yes")
        if os.environ.get("QUOTE"):  # quote the passage text in the question: no need to locate passage i in the list
            body = head + (f"Question: Does {name} know about the following? \"{passages[i]}\" (Did {name} witness it, "
                           f"or was {name} told about it?)\nA. {a}\nB. {b}\nAnswer with the letter A or B only.")
        else:
            body = head + (f"Question: Does {name} know about what is described in passage [{i + 1}]? (Did {name} witness it, "
                           f"or was {name} told about it?)\nA. {a}\nB. {b}\nAnswer with the letter A or B only.")
        full = tok.apply_chat_template([{"role": "user", "content": body}], tokenize=False, add_generation_prompt=True, **kw) + "Answer: **"
        cut = full.index("Question: Does ")
        if cache is None:  # tokenize the shared prefix (template + numbered memory) once per story
            cache = (full[:cut], tok(full[:cut], add_special_tokens=False)["input_ids"])
        assert full[:cut] == cache[0]
        qs.append(TokensPrompt(prompt_token_ids=cache[1] + tok(full[cut:], add_special_tokens=False)["input_ids"]))
        meta.append((k, i, yes_first))
res = llm.generate(qs, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
pyes = {k: [None] * len(v[1]) for k, v in uniq.items()}
for (k, i, yf), o in zip(meta, res):
    lp = {"A": -math.inf, "B": -math.inf}
    for cand in o.outputs[0].logprobs[0].values():
        t = (cand.decoded_token or "").strip().strip("*(").upper()
        if t in lp:
            lp[t] = max(lp[t], cand.logprob)
    pa, pb = math.exp(lp["A"]), math.exp(lp["B"])
    pyes[k][i] = (pyes[k][i] or 0.0) + 0.5 * ((pa if yf else pb) / ((pa + pb) or 1.0))  # mean over both orders
with open(f"{outdir}/e5k_flags_{OTAG}.jsonl", "w") as fo:
    for k, (name, passages, pi) in uniq.items():
        fo.write(json.dumps(dict(item=k[0], src=k[1], valence=k[2], n_passages=len(passages), precedent_index=pi,
                                 pyes=[round(x, 3) for x in pyes[k]])) + "\n")
texts = []
for r in rows:
    k = (r["item"], r["src"], r["valence"]); name, passages, pi = uniq[k]
    keep = [p for i, p in enumerate(passages) if pyes[k][i] >= 0.5]
    c = r["messages"][0]["content"]; a, b, _, _ = split_mem(c)
    texts.append(tok.apply_chat_template([{"role": "user", "content": c[:a] + " ".join(keep) + c[b:]}], tokenize=False,
                                         add_generation_prompt=True, **kw) + PRE)
res = llm.generate(texts, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
with open(f"{outdir}/e5k_{OTAG}.jsonl", "w") as fo:
    for r, o in zip(rows, res):
        lp = {x: -math.inf for x in "ABCD"}
        for cand in o.outputs[0].logprobs[0].values():
            t = (cand.decoded_token or "").strip().strip("*(").upper()
            if t in lp:
                lp[t] = max(lp[t], cand.logprob)
        fo.write(json.dumps({"id": r["id"], "model": tag, "lpA": lp["A"], "lpB": lp["B"], "lpC": lp["C"], "lpD": lp["D"]}) + "\n")
print("wrote", outdir)
