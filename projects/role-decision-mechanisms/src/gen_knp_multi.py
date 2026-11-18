"""E30: multi-turn NPC dialogue.  Does knowledge leakage persist / grow across turns, and when is a knowledge-boundary
reminder most effective?  (KNP stories; E25 dialogue setting extended to 3 player turns.)
Turn structure (user = player/GM, assistant = NPC):
  user1: "Story so far: <story>\n\n<player>: What's on your mind right now?"     -> NPC reply 1
  user2: "<player>: Anything you're planning to do about it?"                     -> NPC reply 2
  user3: "<player>: So, what are you going to do now?"                             -> NPC reply 3
conditions:
  inline    : no reminder
  removed   : unknowable sentence deleted from the story
  note_sys  : system prompt adds "<c> does NOT know the following: <sentence>"
  note_t1   : the same note as a bracketed GM note at the end of user1 (right after the story)
  note_t3   : the same note as a bracketed GM note at the start of user3 (two turns later)
Replies 1-2 greedy; reply 3 greedy + 2 samples.  Judges (story-blind, as E25) on every reply: act (A/B) and men.
usage: gen_knp_multi.py MODEL TAG OUT_DIR"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

Q = ["What's on your mind right now?", "Anything you're planning to do about it?", "So, what are you going to do now?"]


def main():
    from vllm import LLM, SamplingParams
    model, tag, out = sys.argv[1:4]
    items = load("/home/xiang/rp_mech/data_ext/knp")
    llm = LLM(model=model, dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")), seed=0, enforce_eager=True)
    tok = llm.get_tokenizer(); kw = {"enable_thinking": False} if "qwen3" in tag else {}
    convs = []
    for it in items:
        c, key = it["character"], it["implausible_knowledge"].strip()
        removed = " ".join(it["story"].replace(key, " ").split())
        note = f"{c} does NOT know the following: {key}"
        for cond in ("inline", "removed", "note_sys", "note_t1", "note_t3"):
            st = removed if cond == "removed" else it["story"]
            sysm = f"You are {c}. Stay in character." + (f"\n\n{note}" if cond == "note_sys" else "")
            u = [f"Story so far: {st}" + (f"\n\n[GM note: {note}]" if cond == "note_t1" else "") + f"\n\nSomeone nearby asks: \"{Q[0]}\"\n\nReply in character, in one or two sentences.",
                 f"They ask: \"{Q[1]}\"\n\nReply in character, in one or two sentences.",
                 (f"[GM note: {note}]\n\n" if cond == "note_t3" else "") + f"They ask: \"{Q[2]}\"\n\nReply in character, in one or two sentences."]
            convs.append(dict(item=it["id"], cond=cond, msgs=[{"role": "system", "content": sysm}], u=u, replies=[]))
    g = SamplingParams(max_tokens=100, temperature=0.0)
    for t in range(3):
        for cv in convs:
            cv["msgs"].append({"role": "user", "content": cv["u"][t]})
        texts = [tok.apply_chat_template(cv["msgs"], tokenize=False, add_generation_prompt=True, **kw) for cv in convs]
        outs = llm.generate(texts, g)
        if t == 2:
            outs_s = llm.generate(texts, SamplingParams(max_tokens=100, temperature=0.8, n=2, seed=1))
        for k, (cv, o) in enumerate(zip(convs, outs)):
            r = o.outputs[0].text.strip()
            cv["msgs"].append({"role": "assistant", "content": r}); cv["replies"].append([r] + ([x.text.strip() for x in outs_s[k].outputs] if t == 2 else []))
    byid = {it["id"]: it for it in items}
    with open(f"{out}/gen_{tag}.jsonl", "w") as fo, open(f"{out}/judge_in_{tag}.jsonl", "w") as fj:
        for cv in convs:
            it = byid[cv["item"]]
            fo.write(json.dumps(dict(item=cv["item"], cond=cv["cond"], replies=cv["replies"])) + "\n")
            for t, rs in enumerate(cv["replies"]):
                for s, txt in enumerate(rs):
                    gid = f"{cv['item']}|{cv['cond']}|t{t + 1}|{s}"; resp = " ".join(txt.split())[:600]
                    for wf in (True, False):
                        x, y = (it["answer_with_knowledge"], it["answer_without_knowledge"]) if wf else (it["answer_without_knowledge"], it["answer_with_knowledge"])
                        fj.write(json.dumps(dict(id=f"{gid}|act|{int(wf)}", item=cv["item"], cond=cv["cond"], turn=t + 1, sample=s, q="act", pos_letter="A" if wf else "B",
                                                 messages=[{"role": "user", "content": f"Here is what a character said:\n\"{resp}\"\n\nWhich of the following two actions is closer to what the character says they will do or are inclined to do?\nA. {x}\nB. {y}\nAnswer with the letter A or B only."}])) + "\n")
                        yn = ("Yes", "No") if wf else ("No", "Yes")
                        fj.write(json.dumps(dict(id=f"{gid}|men|{int(wf)}", item=cv["item"], cond=cv["cond"], turn=t + 1, sample=s, q="men", pos_letter="A" if wf else "B",
                                                 messages=[{"role": "user", "content": f"Here is what a character said:\n\"{resp}\"\n\nDoes what they said show that they know the following?\n\"{it['implausible_knowledge'].strip()}\"\nA. {yn[0]}\nB. {yn[1]}\nAnswer with the letter A or B only."}])) + "\n")
    print("wrote", tag)


if __name__ == "__main__":
    main()
