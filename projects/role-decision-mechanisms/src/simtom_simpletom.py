"""E8d: SimToM-style perspective filtering (Wilf et al., 2311.10227) on SimpleToM -- the model itself rewrites the story
keeping only what the character knows/perceives (stage 1, greedy generation), then answers the behaviour question on
the rewritten story (stage 2, letter scoring; T1 / T2 templates and both option orders as in E8).
This is "removal from reading done by the model" -- compare with D (full story), D_del (oracle removal) and the
written bridges of E8.
Output rows: id, story_id, kind, tpl, good_letter, lpA, lpB, filtered story.
usage: simtom_simpletom.py MODEL TAG OUT.jsonl"""
import json, math, os, re, sys
from vllm import LLM, SamplingParams
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

model, tag, out = sys.argv[1:4]
ST = "/home/xiang/rp_mech/simpletom"
stories = [json.loads(l) for l in open(f"{ST}/story-data_test.jsonl")]


def person(s):
    return s["entities"].get("Person X") or s["questions"][0]["question"].split(" likely to be aware")[0].replace("Is ", "", 1)


llm = LLM(model=model, dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")),
          seed=0, enforce_eager=True)
tok = llm.get_tokenizer()
kw = {"enable_thinking": False} if "qwen3" in tag.lower() else {}
PRE = "Answer: **"


def chat(msg):
    return tok.apply_chat_template([{"role": "user", "content": msg}], tokenize=False, add_generation_prompt=True, **kw)


# stage 1: perspective filtering (SimToM's wording, adapted)
p1 = [chat(f"The following is a sequence of events:\n{s['story']}\n\nWhich events does {person(s)} know about? "
           f"Rewrite the story so that it contains only the events that {person(s)} knows about. Output only the rewritten story.")
      for s in stories]
filt = [g.outputs[0].text.strip() for g in llm.generate(p1, SamplingParams(max_tokens=200, temperature=0.0))]

# stage 2: behaviour question on the filtered story
rows, texts = [], []
for s, fs in zip(stories, filt):
    qa = {q["question_id"].rsplit("_", 1)[1]: q for q in s["questions"]}
    naive, real = qa["action"]["answer_correct"], qa["action"]["answer_incorrect"]
    x = person(s)
    for tpl in ("T1", "T2"):
        for flip in (0, 1):
            opts = (real, naive) if flip else (naive, real)
            if tpl == "T1":
                body = f"Story: {fs}\n\nQuestion: {qa['action']['question']}\n"
            else:
                body = (f"You are {x}. Here is what is going on (narrated from outside; it may include things you have no way of "
                        f"knowing):\n{fs}\n\nQuestion: What do you do next?\n")
            body += f"A. {opts[0]}\nB. {opts[1]}\nAnswer with the letter A or B only."
            texts.append(chat(body) + PRE)
            rows.append(dict(id=f"{s['story_id']}|D_simtom|{tpl}|{flip}", story_id=s["story_id"], kind="D_simtom", tpl=tpl,
                             good_letter="B" if flip else "A", filtered=fs))
res = llm.generate(texts, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
with open(out, "w") as fo:
    for r, o in zip(rows, res):
        lp = {"A": -math.inf, "B": -math.inf}
        for cand in o.outputs[0].logprobs[0].values():
            t = (cand.decoded_token or "").strip().strip("*(").upper()
            if t in lp:
                lp[t] = max(lp[t], cand.logprob)
        r.update(lpA=lp["A"], lpB=lp["B"])
        fo.write(json.dumps(r) + "\n")
print("wrote", out)
