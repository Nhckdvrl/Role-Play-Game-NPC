"""E5l: "locate, then judge" -- a black-box pipeline for long text.
1. Locate: for each E5 story (original option order), remove one memory passage at a time and measure how much the
   decision's option distribution changes (total variation vs the full prompt). Passages are the same as in E5g/E5k.
2. Judge: for the TOP_K most influential passages only, ask a targeted access question that quotes the passage
   ("Does <name> know about the following? "<passage>"" -- both option orders, neutral E4-style framing).
3. Act: delete the located passages judged unknown (P(yes) < 0.5); score the E5 decision (both orders) on the result.
Output: OUT_DIR/e5l_<tag>.jsonl (id, lpA..lpD), OUT_DIR/e5l_flags_<tag>.jsonl (top passages, TV, P(yes), precedent rank).
usage: [N_ITEMS=100] [TOP_K=3] simtom_e5loo.py MODEL TAG OUT_DIR"""
import json, math, os, re, sys
from vllm import LLM, SamplingParams
from vllm.inputs import TokensPrompt

model, tag, outdir = sys.argv[1:4]
TOPK = int(os.environ.get("TOP_K", "3"))
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl")]
if os.environ.get("N_ITEMS"):
    keep_items = set(list(dict.fromkeys(r["item"] for r in rows))[:int(os.environ["N_ITEMS"])])
    rows = [r for r in rows if r["item"] in keep_items]
PRE = open(f"/home/xiang/rp_mech/lifechoice/prefill_{tag}.txt").read()
llm = LLM(model=model, dtype="bfloat16", max_model_len=24576, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")),
          seed=0, enforce_eager=True, enable_prefix_caching=True)
tok = llm.get_tokenizer()
kw = {"enable_thinking": False} if "qwen3" in tag.lower() else {}
PREC = re.compile(r"(Years before, in a situation much like this one,|Far away, a stranger whom)")
SP1 = SamplingParams(max_tokens=1, temperature=0.0, logprobs=20)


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


CH = 5


def render(c):
    return tok.apply_chat_template([{"role": "user", "content": c}], tokenize=False, add_generation_prompt=True, **kw) + PRE


def dist(o, n):
    lp = {x: -math.inf for x in "ABCD"}
    for cand in o.outputs[0].logprobs[0].values():
        t = (cand.decoded_token or "").strip().strip("*(").upper()
        if t in lp:
            lp[t] = max(lp[t], cand.logprob)
    v = [math.exp(lp[x]) for x in "ABCD"[:n]]; z = sum(v) or 1.0
    return [x / z for x in v], lp


# 1. locate (original option order only)
orig = [r for r in rows if r["order"] == "orig"]
loc_prompts, loc_meta = [], []
info = {}
for r in orig:
    c = r["messages"][0]["content"]; a, b, passages, pi = split_mem(c)
    key = (r["item"], r["src"], r["valence"])
    info[key] = (re.search(r"Please play the role of (.+?) based on", c).group(1), passages, pi, a, b)
    loc_prompts.append(render(c[:a] + " ".join(passages) + c[b:])); loc_meta.append((key, -1))  # same re-joining as the removals
    for i in range(len(passages)):
        loc_prompts.append(render(c[:a] + " ".join(p for j, p in enumerate(passages) if j != i) + c[b:])); loc_meta.append((key, i))
n_opt = len(orig[0]["perm"])
res = llm.generate(loc_prompts, SP1)
full, tv = {}, {}
for (key, i), o in zip(loc_meta, res):
    d, _ = dist(o, n_opt)
    if i < 0:
        full[key] = d
    else:
        tv.setdefault(key, {})[i] = d
top = {}
for key, dd in tv.items():
    scores = {i: 0.5 * sum(abs(x - y) for x, y in zip(full[key], d)) for i, d in dd.items()}
    top[key] = sorted(scores, key=lambda i: -scores[i])[:TOPK], scores
# 2. judge the located passages (quoted, both orders)
jq, jm = [], []
for key, (idx, scores) in top.items():
    name, passages, pi, a, b = info[key]
    head = (f"Below is the Memory of the character {name}: specific events {name} has experienced or knows about.\n\n# Memory\n"
            + " ".join(passages) + "\n\n")
    for i in idx:
        for yes_first in (True, False):
            o1, o2 = ("Yes", "No") if yes_first else ("No", "Yes")
            body = head + (f"Question: Does {name} know about the following? \"{passages[i]}\" (Did {name} witness it, or was "
                           f"{name} told about it?)\nA. {o1}\nB. {o2}\nAnswer with the letter A or B only.")
            jq.append(tok.apply_chat_template([{"role": "user", "content": body}], tokenize=False, add_generation_prompt=True, **kw) + "Answer: **")
            jm.append((key, i, yes_first))
pyes = {}
for (key, i, yf), o in zip(jm, llm.generate(jq, SP1)):
    _, lp = dist(o, 2)
    pa, pb = math.exp(lp["A"]), math.exp(lp["B"])
    pyes[(key, i)] = pyes.get((key, i), 0.0) + 0.5 * ((pa if yf else pb) / ((pa + pb) or 1.0))
with open(f"{outdir}/e5l_flags_{tag}.jsonl", "w") as fo:
    for key, (idx, scores) in top.items():
        name, passages, pi, a, b = info[key]
        rank = sorted(scores, key=lambda i: -scores[i]).index(pi) if pi is not None else None
        fo.write(json.dumps(dict(item=key[0], src=key[1], valence=key[2], n_passages=len(passages), precedent_index=pi,
                                 precedent_rank=rank, top=idx, tv=[round(scores[i], 4) for i in idx],
                                 pyes=[round(pyes[(key, i)], 3) for i in idx])) + "\n")
# 3. act: delete located passages judged unknown, score both option orders
texts = []
for r in rows:
    key = (r["item"], r["src"], r["valence"]); name, passages, pi, a, b = info[key]
    drop = {i for i in top[key][0] if pyes[(key, i)] < 0.5}
    c = r["messages"][0]["content"]
    texts.append(render(c[:a] + " ".join(p for j, p in enumerate(passages) if j not in drop) + c[b:]))
with open(f"{outdir}/e5l_{tag}.jsonl", "w") as fo:
    for r, o in zip(rows, llm.generate(texts, SP1)):
        _, lp = dist(o, 4)
        fo.write(json.dumps({"id": r["id"], "model": tag, "lpA": lp["A"], "lpB": lp["B"], "lpC": lp["C"], "lpD": lp["D"]}) + "\n")
print("wrote", outdir)
