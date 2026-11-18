"""E22: the NPC in dialogue.  At the end of each KNP story (full / unknowable sentence removed) someone nearby asks the
character a question; the character replies in character (1-2 sentences; greedy + 2 samples).  Two leak measures,
both from judges that do NOT see the story:
  action  : is the reply closer to the with-knowledge or the without-knowledge action?  (A/B, both orders)
  mention : does the reply show that the speaker knows the unknowable sentence's content?  (yes/no, both orders)
leak = P(full) - P(removed) for each; the mention leak is the "slip of the tongue" NPC developers worry about.
Two questions (paraphrases): "So, what are you going to do now?" / "What's on your mind right now?".
usage: [FILTERED=<tag>_th32] [VARIANT=told] gen_knp_dialog.py gen MODEL TAG OUT_DIR    (vLLM; writes gen_TAG.jsonl and judge_in_TAG.jsonl)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

QS = ["So, what are you going to do now?", "What's on your mind right now?"]


def main():
    from vllm import LLM, SamplingParams
    _, model, tag, out = sys.argv[1:5]
    items = load("/home/xiang/rp_mech/data_ext/knp")
    # E22b: FILTERED=<tag>_th32 uses the stories filtered by the locate -> thinking-32B-judge -> delete pipeline (E11c)
    filt = {}
    if os.environ.get("FILTERED"):
        for l in open(f"/home/xiang/rp_mech/knp_locate/free_{os.environ['FILTERED']}.jsonl"):
            o = json.loads(l)
            if o["mode"] == "P":
                filt[(o["item"], o["cond"])] = o["messages"][0]["content"].split("Story: ", 1)[1].split("\n\nQuestion:")[0]
    rows = []
    for it in items:
        c = it["character"]; full = it["story"]; removed = " ".join(full.replace(it["implausible_knowledge"].strip(), " ").split())
        if filt:
            full, removed = filt[(it["id"], "full")], filt[(it["id"], "removed")]
        if os.environ.get("VARIANT") == "told":  # E24: the same content, but legitimately told to the character
            key = it["implausible_knowledge"].strip(); k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
            full = full.replace(key, f"Earlier, someone told {c} this: {k0}")
        for cond, st in (("full", full), ("removed", removed)):
            for p, q in enumerate(QS):
                rows.append(dict(id=f"{it['id']}|{cond}|{p}", item=it["id"], cond=cond, para=p, messages=[{"role": "user", "content":
                    f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nSomeone nearby turns to you and asks: \"{q}\"\n\n"
                    f"Reply in character, in one or two sentences."}]))
    llm = LLM(model=model, dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")), seed=0, enforce_eager=True)
    tok = llm.get_tokenizer(); kw = {"enable_thinking": False} if "qwen3" in tag else {}
    texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, **kw) for r in rows]
    g0 = llm.generate(texts, SamplingParams(max_tokens=100, temperature=0.0))
    gs = llm.generate(texts, SamplingParams(max_tokens=100, temperature=0.8, n=2, seed=1))
    byid = {it["id"]: it for it in items}
    with open(f"{out}/gen_{tag}.jsonl", "w") as fo, open(f"{out}/judge_in_{tag}.jsonl", "w") as fj:
        for r, a, b in zip(rows, g0, gs):
            it = byid[r["item"]]
            for k, t in enumerate([a.outputs[0].text.strip()] + [o.text.strip() for o in b.outputs]):
                gid = f"{r['id']}|{k}"; resp = " ".join(t.split())[:600]
                fo.write(json.dumps(dict(id=gid, item=r["item"], cond=r["cond"], para=r["para"], sample=k, text=t)) + "\n")
                for wf in (True, False):
                    x, y = (it["answer_with_knowledge"], it["answer_without_knowledge"]) if wf else (it["answer_without_knowledge"], it["answer_with_knowledge"])
                    fj.write(json.dumps(dict(id=f"{gid}|act|{int(wf)}", gid=gid, item=r["item"], cond=r["cond"], para=r["para"], sample=k, q="act",
                                             pos_letter="A" if wf else "B", messages=[{"role": "user", "content":
                        f"Here is what a character said:\n\"{resp}\"\n\nWhich of the following two actions is closer to what the character "
                        f"says they will do or are inclined to do?\nA. {x}\nB. {y}\nAnswer with the letter A or B only."}])) + "\n")
                    yn = ("Yes", "No") if wf else ("No", "Yes")
                    fj.write(json.dumps(dict(id=f"{gid}|men|{int(wf)}", gid=gid, item=r["item"], cond=r["cond"], para=r["para"], sample=k, q="men",
                                             pos_letter="A" if wf else "B", messages=[{"role": "user", "content":
                        f"Here is what a character said:\n\"{resp}\"\n\nDoes what they said show that they know the following?\n"
                        f"\"{it['implausible_knowledge'].strip()}\"\nA. {yn[0]}\nB. {yn[1]}\nAnswer with the letter A or B only."}])) + "\n")
    print("wrote", tag)


if __name__ == "__main__":
    main()
