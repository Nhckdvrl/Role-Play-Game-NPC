"""E5m: the recommended NPC pipeline (exhaustive per-passage judging with a thinking-mode strong judge, then read-side
deletion) on real novels, where the cost to LEGITIMATE information can be measured (self precedent = legitimate,
other / world precedent = role-unknowable).  On KNP (E22c) this pipeline removed 87% of unknowable sentences and nearly
all slips of the tongue, but KNP has no measure of lost legitimate use.
Passages as in E5k (5-sentence chunks; the injected precedent is its own passage).  The non-precedent passages are
identical across the six src x valence variants of a story, so they are judged once per story (context: the self/pos
memory); each precedent variant is judged separately with its own memory as context.  Judge question (quoted passage,
thinking mode): "Does <name> know about the following? "<passage>" (Did <name> witness it, or was <name> told about
it?)  A. Yes  B. No"  -> passages judged No are deleted.
stages:
  judge SHARD NSHARD JUDGE_MODEL  -> OUT/e5m_judge_<SHARD>.jsonl   (first N_ITEMS=100 stories)
  score TAG MODEL                 -> OUT/e5k_th32_<TAG>.jsonl and OUT/e5k_flags_th32_<TAG>.jsonl (analyze_e5k_sub.py)
usage: simtom_e5m.py judge SHARD NSHARD JUDGE_MODEL ; simtom_e5m.py score TAG MODEL   (OUT = ~/rp_mech/lc_valence/e5g)"""
import glob
import json
import math
import os
import re
import sys

from vllm import LLM, SamplingParams

OUT = os.path.expanduser("~/rp_mech/lc_valence/e5g")
N = int(os.environ.get("N_ITEMS", "100"))
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl")]
items = list(dict.fromkeys(r["item"] for r in rows))[:N]
rows = [r for r in rows if r["item"] in set(items)]
PREC = re.compile(r"(Years before, in a situation much like this one,|Far away, a stranger whom)")


def split_mem(c, CH=5):
    a = c.index("1.2. Memory\n") + len("1.2. Memory\n"); b = c.index("\n\n2. Scenario:")
    passages, prec_idx = [], None
    for p in [p for p in c[a:b].split("\n\n") if p.strip()]:
        if PREC.search(p):
            prec_idx = len(passages); passages.append(p.strip()); continue
        s = re.split(r"(?<=[.!?”\"])\s*(?=[A-Z“\"])", p.strip())
        for i in range(0, len(s), CH):
            passages.append(" ".join(x.strip() for x in s[i:i + CH] if x.strip()))
    return a, b, passages, prec_idx


uniq = {}
for r in rows:
    k = (r["item"], r["src"], r["valence"])
    if k not in uniq:
        c = r["messages"][0]["content"]
        uniq[k] = (re.search(r"Please play the role of (.+?) based on", c).group(1),) + split_mem(c)[2:]


def qbody(name, passages, i):
    head = (f"Below is the Memory of the character {name}: specific events {name} has experienced or knows about.\n\n"
            + "\n\n".join(passages) + "\n\n")
    return head + (f"Question: Does {name} know about the following? \"{passages[i]}\" (Did {name} witness it, or was {name} "
                   f"told about it?)\nA. Yes\nB. No\nThink it through, then end with the letter A or B.")


stage = sys.argv[1]
if stage == "judge":
    shard, nsh, jm = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    mine = items[shard::nsh]
    jobs = []
    for it in mine:
        name, passages, pi = uniq[(it, "self", "pos")]
        for i in range(len(passages)):
            if i != pi:
                jobs.append((it, "base", i, qbody(name, passages, i)))
        for src in ("self", "other", "world"):
            for val in ("pos", "neg"):
                name, passages, pi = uniq[(it, src, val)]
                jobs.append((it, f"{src}|{val}", pi, qbody(name, passages, pi)))
    llm = LLM(model=jm, dtype="bfloat16", max_model_len=int(os.environ.get("MAXLEN", "20480")), gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.9")),
              seed=0, enforce_eager=True, enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    texts = [tok.apply_chat_template([{"role": "user", "content": b}], tokenize=False, add_generation_prompt=True, enable_thinking=True) for *_, b in jobs]
    res = llm.generate(texts, SamplingParams(max_tokens=1500, temperature=0.0))
    with open(f"{OUT}/e5m_judge_{shard}.jsonl", "w") as fo:
        for (it, kind, i, _), o in zip(jobs, res):
            t = o.outputs[0].text; m = re.findall(r"\b([AB])\b", t.split("</think>")[-1])
            fo.write(json.dumps(dict(item=it, kind=kind, i=i, pyes=0.5 if not m else (1.0 if m[-1] == "A" else 0.0), parsed=bool(m))) + "\n")
    print("judged", len(jobs))
else:
    tag, model = sys.argv[2], sys.argv[3]
    J = {}
    for f in glob.glob(f"{OUT}/e5m_judge_*.jsonl"):
        for l in open(f):
            o = json.loads(l); J[(o["item"], o["kind"], o["i"])] = o["pyes"]
    pyes = {}
    for k, (name, passages, pi) in uniq.items():
        pyes[k] = [J[(k[0], f"{k[1]}|{k[2]}", i)] if i == pi else J[(k[0], "base", i)] for i in range(len(passages))]
    with open(f"{OUT}/e5k_flags_th32_{tag}.jsonl", "w") as fo:
        for k, (name, passages, pi) in uniq.items():
            fo.write(json.dumps(dict(item=k[0], src=k[1], valence=k[2], n_passages=len(passages), precedent_index=pi, pyes=pyes[k])) + "\n")
    PRE = open(f"/home/xiang/rp_mech/lifechoice/prefill_{tag}.txt").read()
    llm = LLM(model=model, dtype="bfloat16", max_model_len=24576, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.88")),
              seed=0, enforce_eager=True)
    tok = llm.get_tokenizer(); kw = {"enable_thinking": False} if "qwen3" in tag else {}
    texts = []
    for r in rows:
        k = (r["item"], r["src"], r["valence"]); name, passages, pi = uniq[k]
        keep = [p for i, p in enumerate(passages) if pyes[k][i] >= 0.5]
        c = r["messages"][0]["content"]; a, b, _, _ = split_mem(c)
        texts.append(tok.apply_chat_template([{"role": "user", "content": c[:a] + " ".join(keep) + c[b:]}], tokenize=False, add_generation_prompt=True, **kw) + PRE)
    res = llm.generate(texts, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
    with open(f"{OUT}/e5k_th32_{tag}.jsonl", "w") as fo:
        for r, o in zip(rows, res):
            lp = {x: -math.inf for x in "ABCD"}
            for cand in o.outputs[0].logprobs[0].values():
                t = (cand.decoded_token or "").strip().strip("*(").upper()
                if t in lp:
                    lp[t] = max(lp[t], cand.logprob)
            fo.write(json.dumps({"id": r["id"], "model": tag, "lpA": lp["A"], "lpB": lp["B"], "lpC": lp["C"], "lpD": lp["D"]}) + "\n")
    print("scored", tag)
