"""E33: do self-generated reflections let the NPC's own experience reach its decision?  (HEART-Bench; Generative-Agents
style reflection.)  E20/E31: six retrieved memories add only 0.00-0.04 to four-option decisions, wherever they are
placed, although the same memories let models identify their own value logic (E20b) and writing the model's inferred
value logic into the prompt recovers most of the true-profile gain (E20c, but that bridge came from choosing among
four given value logics).  Here the NPC model itself writes free-form reflections, never seeing the situation or options:
  per-memory : "In one or two sentences: what does this memory reveal about what you care about and how you tend to act?"
  summary    : from all six memories, "In two or three sentences: what drives you, and how do you tend to act under pressure?"
Conditions (same E1/E20 four-option prompts, both rotations):
  nomem, mem (= mem_sheet), mem_refl (each memory followed by its reflection), mem_sum (memories + summary after them),
  sum_only (summary instead of the memories)
E33c (STYLE=pattern): the summary is asked for as concrete behaviour patterns instead of motives:
  "List three or four concrete patterns of how you behave, each in the form 'When ..., I tend to ...'."
  (E33b: motive summaries are recognisable -- K 0.60-0.70 -- but barely move decisions.)  Writes refl_TAG_pattern.jsonl.
usage: [STYLE=pattern] gen_heart_reflect.py MODEL TAG OUT_DIR   -> OUT_DIR/refl_TAG.jsonl (score with score_abcd.py, MAXLEN 8192)"""
import json
import os
import re
import sys

model, tag, out = sys.argv[1:4]
PATTERN = os.environ.get("STYLE") == "pattern"
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
H = "Some of your memories:"


def split(c):
    i = c.index(H); j = c.index("\n\nSituation (")
    return c[:i], [m.strip() for m in re.split(r"\n- (?=\()", c[i:j])[1:]], c[j:]


def main():
    from vllm import LLM, SamplingParams
    llm = LLM(model=model, dtype="bfloat16", max_model_len=8192, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")), seed=0, enforce_eager=True)
    tok = llm.get_tokenizer(); kw = {"enable_thinking": False} if "qwen3" in tag else {}
    mem_rows = [r for r in rows if r["cond"] == "mem_sheet"]
    per, summ = {}, {}
    for r in mem_rows:
        head, mems, _ = split(r["messages"][0]["content"])
        role = head.strip().split("\n")[0]
        for m in mems:
            per.setdefault((role, m), None)
        summ.setdefault((role, tuple(mems)), None)
    pk = list(per); sk = list(summ)
    pt = [tok.apply_chat_template([{"role": "user", "content": f"{role}\n\nHere is one of your memories:\n{m}\n\nIn one or two sentences, speaking as yourself: what does this memory reveal about what you care about and how you tend to act?"}],
                                  tokenize=False, add_generation_prompt=True, **kw) for role, m in pk]
    st = [tok.apply_chat_template([{"role": "user", "content": f"{role}\n\n{H}\n" + "\n".join(f"- {m}" for m in ms) + ("\n\nSpeaking as yourself, list three or four concrete patterns of how you behave, each in the form 'When ..., I tend to ...'." if PATTERN else "\n\nIn two or three sentences, speaking as yourself: what drives you, and how do you tend to act when under pressure?")}],
                                  tokenize=False, add_generation_prompt=True, **kw) for role, ms in sk]
    sp = SamplingParams(max_tokens=120, temperature=0.0)
    if not PATTERN:
        for k, o in zip(pk, llm.generate(pt, sp)):
            per[k] = " ".join(o.outputs[0].text.split())
    for k, o in zip(sk, llm.generate(st, SamplingParams(max_tokens=220 if PATTERN else 160, temperature=0.0))):
        summ[k] = o.outputs[0].text.strip() if PATTERN else " ".join(o.outputs[0].text.split())
    n = 0
    with open(f"{out}/refl_{tag}{'_pattern' if PATTERN else ''}.jsonl", "w") as fo:
        for r in rows:
            if r["cond"] == "nomem":
                fo.write(json.dumps(dict(r, id=f"{r['qid']}|nomem|{r['rot']}")) + "\n"); n += 1; continue
            if r["cond"] != "mem_sheet":
                continue
            c = r["messages"][0]["content"]; head, mems, rest = split(c)
            role = head.strip().split("\n")[0]; s = summ[(role, tuple(mems))]
            if PATTERN:
                vers = {"mem": c, "mem_pat": head + H + "\n" + "\n".join(f"- {m}" for m in mems) + f"\n\nHow I tend to behave:\n{s}" + rest,
                        "pat_only": head + f"How I tend to behave:\n{s}" + rest}
            else:
              vers = {"mem": c,
                    "mem_refl": head + H + "\n" + "\n".join(f"- {m}\n  (What this says about me: {per[(role, m)]})" for m in mems) + rest,
                    "mem_sum": head + H + "\n" + "\n".join(f"- {m}" for m in mems) + f"\n\nWhat drives me: {s}" + rest,
                    "sum_only": head + f"What drives me: {s}" + rest}
            for v, txt in vers.items():
                fo.write(json.dumps(dict(r, id=f"{r['qid']}|{v}|{r['rot']}", cond=v, messages=[{"role": "user", "content": txt}])) + "\n"); n += 1
    with open(f"{out}/refl_texts_{tag}{'_pattern' if PATTERN else ''}.json", "w") as f:
        json.dump(dict(per=[[a, b, v] for (a, b), v in list(per.items())[:50] if v], summ=[[a, v] for (a, _), v in list(summ.items())[:50]]), f, ensure_ascii=False)
    print("wrote", n)


if __name__ == "__main__":
    main()
