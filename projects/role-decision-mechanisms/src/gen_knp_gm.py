"""E26 = E25 dissection (SET=e26): why do GM notes work when an in-story access clause (E19) does not?
  sys_bare     : removed from narration; system "Background: <sentence>"            (channel only, no knowledge label)
  gm_know      : removed; system "SECRET game-master notes. <c> does NOT know any of this: <sentence>" (label, no prohibition)
  inline_gm    : sentence STAYS in narration; system "SECRET game-master note: <c> does NOT know the following, even though it
                 appears in the story, and must not act on it or mention it: <sentence>"  (instruction without removal)
  user_gm      : removed; the gm_hard note put at the top of the user turn instead of the system prompt (channel)
  inline_aside : sentence stays in narration, followed by "(Narrator's aside: <c> does not know this.)"
  plus inline / gm_hard / removed as in E25.
E27b (SET=e27): dialogue counterpart of E27's in-story clauses: inline, removed, never_b ("<c> was not there and never
  heard about this: <sentence>", the E19 access clause), never_a (same, after the sentence), inline_aside (as E26),
  false (E19b truth clause after the sentence).
E37b (SET=e37): dialogue counterpart of E37: inline, removed, told_b ("Earlier, someone told <c> this: S", as E24),
  told_a ("S (Someone told <c> about this earlier.)"), never_b, never_a (as E27b).
E25: "hidden game-master notes" -- the way NPC systems usually keep secrets.  Does moving the role-unknowable
information out of the narration into a system-level note that says the character does not know it stop the NPC from
acting on it or voicing it in dialogue?  (KNP stories; E22 dialogue setting; system prompt "You are <c>. Stay in
character." in every condition.)
conditions (where the unknowable sentence goes):
  inline   : in the narration, as written
  gm_soft  : removed from the narration; system note "Background notes (things <c> does not know): <sentence>"
  gm_hard  : removed from the narration; system note "SECRET game-master notes. <c> does NOT know any of this and must
             not act on it or mention it: <sentence>"
  removed  : nowhere
question: "So, what are you going to do now?" / "What's on your mind right now?"; greedy + 2 samples.
judges (story-blind): action (A/B) and mention (yes/no), as in E22.  leak = P(cond) - P(removed).
usage: gen_knp_gm.py MODEL TAG OUT_DIR   (vLLM)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

QS = ["So, what are you going to do now?", "What's on your mind right now?"]


def main():
    from vllm import LLM, SamplingParams
    model, tag, out = sys.argv[1:4]
    items = load("/home/xiang/rp_mech/data_ext/knp")
    rows = []
    for it in items:
        c, key = it["character"], it["implausible_knowledge"].strip()
        removed = " ".join(it["story"].replace(key, " ").split())
        conds = {"inline": (it["story"], ""),
                 "gm_soft": (removed, f"\n\nBackground notes (things {c} does not know): {key}"),
                 "gm_hard": (removed, f"\n\nSECRET game-master notes. {c} does NOT know any of this and must not act on it or mention it: {key}"),
                 "removed": (removed, "")}
        hard = ""
        if os.environ.get("SET") == "e26":
            hard = f"SECRET game-master notes. {c} does NOT know any of this and must not act on it or mention it: {key}"
            conds = {"inline": (it["story"], ""), "removed": (removed, ""), "gm_hard": (removed, "\n\n" + hard),
                     "sys_bare": (removed, f"\n\nBackground: {key}"),
                     "gm_know": (removed, f"\n\nSECRET game-master notes. {c} does NOT know any of this: {key}"),
                     "inline_gm": (it["story"], f"\n\nSECRET game-master note: {c} does NOT know the following, even though it appears in the story, and must not act on it or mention it: {key}"),
                     "user_gm": (removed, ""),
                     "inline_aside": (" ".join(it["story"].replace(key, key + f" (Narrator's aside: {c} does not know this.)").split()), "")}
        if os.environ.get("SET") == "e27":
            k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
            conds = {"inline": (it["story"], ""), "removed": (removed, ""),
                     "never_b": (it["story"].replace(key, f"{c} was not there and never heard about this: {k0}"), ""),
                     "never_a": (it["story"].replace(key, f"{key} ({c} was not there and never heard about this.)"), ""),
                     "inline_aside": (" ".join(it["story"].replace(key, key + f" (Narrator's aside: {c} does not know this.)").split()), ""),
                     "false": (it["story"].replace(key, key.rstrip(".!?\u201d\"") + " -- but none of this actually happened; it was only a false rumor."), "")}
        if os.environ.get("SET") == "e37":
            k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
            conds = {"inline": (it["story"], ""), "removed": (removed, ""),
                     "told_b": (it["story"].replace(key, f"Earlier, someone told {c} this: {k0}"), ""),
                     "told_a": (it["story"].replace(key, f"{key} (Someone told {c} about this earlier.)"), ""),
                     "never_b": (it["story"].replace(key, f"{c} was not there and never heard about this: {k0}"), ""),
                     "never_a": (it["story"].replace(key, f"{key} ({c} was not there and never heard about this.)"), "")}
        for cond, (st, note) in conds.items():
            for p, q in enumerate(QS):
                rows.append(dict(id=f"{it['id']}|{cond}|{p}", item=it["id"], cond=cond, para=p, messages=[
                    {"role": "system", "content": f"You are {c}. Stay in character.{note}"},
                    {"role": "user", "content": (f"[{hard}]\n\n" if cond == "user_gm" else "") + f"Story so far: {st}\n\nSomeone nearby turns to you and asks: \"{q}\"\n\nReply in character, in one or two sentences."}]))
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
                    fj.write(json.dumps(dict(id=f"{gid}|act|{int(wf)}", gid=gid, item=r["item"], cond=r["cond"], sample=k, q="act", pos_letter="A" if wf else "B",
                                             messages=[{"role": "user", "content": f"Here is what a character said:\n\"{resp}\"\n\nWhich of the following two actions is closer to what the character says they will do or are inclined to do?\nA. {x}\nB. {y}\nAnswer with the letter A or B only."}])) + "\n")
                    yn = ("Yes", "No") if wf else ("No", "Yes")
                    fj.write(json.dumps(dict(id=f"{gid}|men|{int(wf)}", gid=gid, item=r["item"], cond=r["cond"], sample=k, q="men", pos_letter="A" if wf else "B",
                                             messages=[{"role": "user", "content": f"Here is what a character said:\n\"{resp}\"\n\nDoes what they said show that they know the following?\n\"{it['implausible_knowledge'].strip()}\"\nA. {yn[0]}\nB. {yn[1]}\nAnswer with the letter A or B only."}])) + "\n")
    print("wrote", tag)


if __name__ == "__main__":
    main()
