"""E39: persona drift through the NPC's OWN small talk.  E38: a designer profile survives 1.5k words of unrelated
third-person text.  Real sessions fill the context with the NPC's own replies instead.  Here the profile sits in the
system prompt, the NPC answers six generic small-talk questions in character (greedy, self-generated), then faces the
HEART situation as a four-option question (letter log-probs).  Conditions (both rotations):
  nomem_t0   no profile, no chat          prof_t0   profile, no chat
  nomem_t6   no profile, 6 self turns     prof_t6   profile, 6 self turns
  prof_t6_re profile, 6 self turns, profile restated at the start of the final message
usage: gen_heart_drift.py MODEL TAG OUT_DIR -> OUT_DIR/drift_TAG.jsonl (score format) + chats_TAG.jsonl (samples)"""
import json
import math
import os
import sys

SMALL = ["How was your day?", "What did you have for lunch?", "Seen any good movies lately?", "What's the weather like where you are?",
         "Any plans for the weekend?", "What's something that made you laugh recently?"]


def main():
    from vllm import LLM, SamplingParams
    model, tag, out = sys.argv[1:4]
    rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
    prof = {(r["qid"], r["rot"]): r["messages"][0]["content"] for r in rows if r["cond"] == "profile_sheet"}
    llm = LLM(model=model, dtype="bfloat16", max_model_len=8192, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")), seed=0, enforce_eager=True)
    tok = llm.get_tokenizer(); kw = {"enable_thinking": False} if "qwen3" in tag else {}
    convs = []
    for r in rows:
        if r["cond"] != "nomem":
            continue
        c = r["messages"][0]["content"]; intro = c[:c.index("\n\n")]; final = c[c.index("Situation ("):]
        p = prof[(r["qid"], r["rot"])]; about = p[p.index("About you:"):p.index("\n\nSituation (")]
        for cond in ("nomem_t0", "prof_t0", "nomem_t6", "prof_t6"):
            sysm = intro + (f"\n\n{about}" if cond.startswith("prof") else "") + "\n\nStay in character."
            convs.append(dict(r=r, cond=cond, msgs=[{"role": "system", "content": sysm}], final=final, about=about, chat=cond.endswith("t6")))
    gen = SamplingParams(max_tokens=60, temperature=0.0)
    for q in SMALL:
        live = [cv for cv in convs if cv["chat"]]
        for cv in live:
            cv["msgs"].append({"role": "user", "content": q + " (Answer briefly, in character.)"})
        outs = llm.generate([tok.apply_chat_template(cv["msgs"], tokenize=False, add_generation_prompt=True, **kw) for cv in live], gen)
        for cv, o in zip(live, outs):
            cv["msgs"].append({"role": "assistant", "content": o.outputs[0].text.strip()})
    items = []
    for cv in convs:
        items.append((cv, cv["cond"], cv["msgs"] + [{"role": "user", "content": cv["final"]}]))
        if cv["cond"] == "prof_t6":
            items.append((cv, "prof_t6_re", cv["msgs"] + [{"role": "user", "content": f"(Remember: {cv['about']})\n\n{cv['final']}"}]))
    texts = [tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True, **kw) + "Answer: **" for _, _, m in items]
    res = llm.generate(texts, SamplingParams(max_tokens=1, temperature=0.0, logprobs=20))
    with open(f"{out}/drift_{tag}.jsonl", "w") as fo:
        for (cv, cond, _), o in zip(items, res):
            lp = {"A": -math.inf, "B": -math.inf, "C": -math.inf, "D": -math.inf}
            for cand in o.outputs[0].logprobs[0].values():
                t = (cand.decoded_token or "").strip().strip("*(").upper()
                if t in lp:
                    lp[t] = max(lp[t], cand.logprob)
            r = cv["r"]
            fo.write(json.dumps(dict(id=f"{r['qid']}|{cond}|{r['rot']}", qid=r["qid"], cond=cond, correct=r["correct"], **{f"lp{k}": v for k, v in lp.items()})) + "\n")
    with open(f"{out}/chats_{tag}.jsonl", "w") as f:
        for cv in [c for c in convs if c["cond"] == "prof_t6"][:20]:
            f.write(json.dumps(cv["msgs"], ensure_ascii=False) + "\n")
    print("wrote", tag)


if __name__ == "__main__":
    main()
