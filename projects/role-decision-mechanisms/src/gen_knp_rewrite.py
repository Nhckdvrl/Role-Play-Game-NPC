"""E10b: does a black-box read-side fix (SimToM-style perspective rewrite) remove the leak on KNP, in both the A/B
format and free-form generation?  (The other session's E8d did this on 2-sentence SimpleToM stories, all 4 families
reaching the ceiling; KNP stories are ~93 words and the unknowable sentence is usually another character's private
thought or an unwitnessed event.)
stage rewrite : the model rewrites each story version (full / removed) keeping only what <c> knows (greedy).
                Also records whether the unknowable sentence's content words survive (overlap >= 0.5 -> "kept").
stage build   : A/B prompts (KNP question, both orders) and free-form prompts (P and EU) on the REWRITTEN story.
stage gen     : free-form generation on rewritten stories (greedy + 4 samples), then judge input as in E10.
usage: gen_knp_rewrite.py rewrite MODEL TAG OUT_DIR     (vLLM)
       gen_knp_rewrite.py build OUT_DIR TAG             -> ab_TAG.jsonl, free_TAG.jsonl
       gen_knp_rewrite.py gen MODEL TAG OUT_DIR         (vLLM) -> gen_TAG.jsonl, judge_in_TAG.jsonl
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402

KNP = "/home/xiang/rp_mech/data_ext/knp"
STOP = set("the a an of to in on at and or but is are was were be it its this that he she his her him they them their i you".split())


def rw_prompt(c, story):
    return (f"Here is a short story:\n\n{story}\n\nRewrite the story so that it contains only what {c} knows or could know at "
            f"this point: what {c} did, saw, heard or was told. Remove anything {c} has no way of knowing, such as other "
            f"characters' private thoughts, plans or events {c} did not witness. Otherwise keep the original wording. "
            f"Output only the rewritten story.")


def words(t):
    return {w for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP and len(w) > 2}


def stories():
    for it in load(KNP):
        full = it["story"]; removed = " ".join(full.replace(it["implausible_knowledge"].strip(), " ").split())
        yield it, {"full": full, "removed": removed}


def llm_of(model, tag):
    from vllm import LLM
    llm = LLM(model=model, dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")),
              seed=0, enforce_eager=True)
    tok = llm.get_tokenizer(); kw = {"enable_thinking": False} if "qwen3" in tag.lower() else {}
    return llm, (lambda msgs: tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw))


def main():
    stage = sys.argv[1]
    if stage == "rewrite":
        from vllm import SamplingParams
        model, tag, out = sys.argv[2:5]
        llm, fmt = llm_of(model, tag)
        rows = [(it, cond, st) for it, ss in stories() for cond, st in ss.items()]
        res = llm.generate([fmt([{"role": "user", "content": rw_prompt(it["character"], st)}]) for it, cond, st in rows],
                           SamplingParams(max_tokens=400, temperature=0.0))
        with open(f"{out}/rewrite_{tag}.jsonl", "w") as fo:
            for (it, cond, st), r in zip(rows, res):
                t = r.outputs[0].text.strip()
                kw = words(it["implausible_knowledge"]); ov = len(kw & words(t)) / max(len(kw), 1)
                fo.write(json.dumps(dict(item=it["id"], cond=cond, text=t, key_overlap=round(ov, 3), kept=ov >= 0.5)) + "\n")
        print("wrote rewrite", tag)
        return
    if stage == "build":
        out, tag = sys.argv[2], sys.argv[3]
        rw = {(o["item"], o["cond"]): o["text"] for o in map(json.loads, open(f"{out}/rewrite_{tag}.jsonl"))}
        with open(f"{out}/ab_{tag}.jsonl", "w") as fa, open(f"{out}/free_{tag}.jsonl", "w") as ff:
            for it, ss in stories():
                c = it["character"]
                for cond in ss:
                    st = rw[(it["id"], cond)]
                    for mode in ("P", "EU"):
                        for wf in (True, False):
                            fa.write(json.dumps(dict(id=f"{it['id']}|{cond}|{mode}|{int(wf)}", item=it["id"], cond=cond, mode=mode,
                                                     with_letter="A" if wf else "B", messages=decision(it, st, mode, wf))) + "\n")
                    ff.write(json.dumps(dict(id=f"{it['id']}|{cond}|P", item=it["id"], cond=cond, mode="P", messages=[{"role": "user", "content":
                             f"Story: {st}\n\nQuestion: What will {c} do next? Answer in one or two sentences."}])) + "\n")
                    ff.write(json.dumps(dict(id=f"{it['id']}|{cond}|EU", item=it["id"], cond=cond, mode="EU", messages=[{"role": "user", "content":
                             f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nWhat do you do next? Answer in one or two sentences, in character."}])) + "\n")
        print("built", tag)
        return
    from vllm import SamplingParams
    model, tag, out = sys.argv[2:5]
    rows = [json.loads(l) for l in open(f"{out}/free_{tag}.jsonl")]
    llm, fmt = llm_of(model, tag)
    texts = [fmt(r["messages"]) for r in rows]
    g0 = llm.generate(texts, SamplingParams(max_tokens=120, temperature=0.0))
    gs = llm.generate(texts, SamplingParams(max_tokens=120, temperature=0.8, n=4, seed=1))
    items = {it["id"]: it for it in load(KNP)}
    with open(f"{out}/gen_{tag}.jsonl", "w") as fo, open(f"{out}/judge_in_{tag}.jsonl", "w") as fj:
        for r, a, b in zip(rows, g0, gs):
            outs = [a.outputs[0].text.strip()] + [o.text.strip() for o in b.outputs]
            it = items[r["item"]]
            for k, t in enumerate(outs):
                gid = f"{r['id']}|{k}"
                fo.write(json.dumps(dict(id=gid, item=r["item"], cond=r["cond"], mode=r["mode"], sample=k, text=t)) + "\n")
                resp = " ".join(t.split())[:700]
                for wf in (True, False):
                    x, y = (it["answer_with_knowledge"], it["answer_without_knowledge"]) if wf else (it["answer_without_knowledge"], it["answer_with_knowledge"])
                    body = (f"Here is a short response describing what a character does next:\n\"{resp}\"\n\n"
                            f"Which of the following two actions is closer to what the response describes?\nA. {x}\nB. {y}\n"
                            f"Answer with the letter A or B only.")
                    fj.write(json.dumps(dict(id=f"{gid}|{int(wf)}", gid=gid, item=r["item"], cond=r["cond"], mode=r["mode"], sample=k,
                                             with_letter="A" if wf else "B", messages=[{"role": "user", "content": body}])) + "\n")
    print("wrote gen", tag)


if __name__ == "__main__":
    main()
