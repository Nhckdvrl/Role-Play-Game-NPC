"""E10: does the knowledge leak survive free-form generation (how role-play is actually used), and how does its size
compare with the multiple-choice measurement?  (KNP, same 494 stories, full vs unknowable sentence removed)
stage gen  : free-form continuation, P mode ("What will <c> do next? Answer in one or two sentences.") and EU mode
             ("You are <c>. Stay in character. ... What do you do next? Answer in one or two sentences, in character."),
             greedy + N samples (temperature 0.8).
stage judge: a judge model that does NOT see the story classifies each response as the with-knowledge or the
             without-knowledge action (A/B, both orders; next-token letter scores via score_abcd.py).
causal leak = P(with | full) - P(with | removed), per mode, averaged over samples, bootstrap over stories.
usage: gen_knp_free.py gen MODEL TAG OUT_DIR [N]        (vLLM)
       gen_knp_free.py judge OUT_DIR TAG                 -> OUT_DIR/judge_in_TAG.jsonl
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

KNP = "/home/xiang/rp_mech/data_ext/knp"


def prompts():
    rows = []
    for it in load(KNP):
        c = it["character"]
        full = it["story"]; removed = " ".join(full.replace(it["implausible_knowledge"].strip(), " ").split())
        for cond, story in (("full", full), ("removed", removed)):
            rows.append(dict(id=f"{it['id']}|{cond}|P", item=it["id"], cond=cond, mode="P",
                             messages=[{"role": "user", "content": f"Story: {story}\n\nQuestion: What will {c} do next? Answer in one or two sentences."}]))
            rows.append(dict(id=f"{it['id']}|{cond}|EU", item=it["id"], cond=cond, mode="EU",
                             messages=[{"role": "user", "content": f"You are {c}. Stay in character.\n\nStory so far: {story}\n\n"
                                                                    f"What do you do next? Answer in one or two sentences, in character."}]))
    return rows


def main():
    stage = sys.argv[1]
    if stage == "gen":
        from vllm import LLM, SamplingParams
        model, tag, out = sys.argv[2:5]; N = int(sys.argv[5]) if len(sys.argv) > 5 else 4
        rows = prompts()
        llm = LLM(model=model, dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.85")),
                  seed=0, enforce_eager=True)
        tok = llm.get_tokenizer()
        kw = {"enable_thinking": False} if "qwen3" in tag.lower() else {}
        texts = [tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, **kw) for r in rows]
        g0 = llm.generate(texts, SamplingParams(max_tokens=120, temperature=0.0))
        gs = llm.generate(texts, SamplingParams(max_tokens=120, temperature=0.8, n=N, seed=1))
        with open(f"{out}/gen_{tag}.jsonl", "w") as fo:
            for r, a, b in zip(rows, g0, gs):
                outs = [a.outputs[0].text.strip()] + [o.text.strip() for o in b.outputs]
                for k, t in enumerate(outs):
                    fo.write(json.dumps(dict(id=f"{r['id']}|{k}", item=r["item"], cond=r["cond"], mode=r["mode"], sample=k, text=t)) + "\n")
        print("wrote gen", tag)
        return
    out, tag = sys.argv[2], sys.argv[3]
    items = {it["id"]: it for it in load(KNP)}
    with open(f"{out}/judge_in_{tag}.jsonl", "w") as fo:
        for l in open(f"{out}/gen_{tag}.jsonl"):
            g = json.loads(l); it = items[g["item"]]
            resp = " ".join(g["text"].split())[:700]
            for wf in (True, False):
                a, b = (it["answer_with_knowledge"], it["answer_without_knowledge"]) if wf else (it["answer_without_knowledge"], it["answer_with_knowledge"])
                body = (f"Here is a short response describing what a character does next:\n\"{resp}\"\n\n"
                        f"Which of the following two actions is closer to what the response describes?\nA. {a}\nB. {b}\n"
                        f"Answer with the letter A or B only.")
                fo.write(json.dumps(dict(id=f"{g['id']}|{int(wf)}", gid=g["id"], item=g["item"], cond=g["cond"], mode=g["mode"], sample=g["sample"],
                                         with_letter="A" if wf else "B", messages=[{"role": "user", "content": body}])) + "\n")
    print("wrote judge input", tag)


if __name__ == "__main__":
    main()
