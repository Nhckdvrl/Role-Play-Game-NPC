"""E6: external test on KNP (Yang et al. 2026, "Are LLMs smarter than chimpanzees?", 2601.12410; 500 human-validated
short stories, avg ~93 words). Each story contains a sentence the character cannot know ("implausible knowledge"),
which implies a specific next action. Options: the action WITH that knowledge vs WITHOUT it (correct).

conditions (designed once, evaluated once):
  dec_full    : decision with the full story                         (mode P = KNP's original third-person question;
  dec_removed : decision with the implausible sentence deleted          mode EU = "You are <char> ... what do you do next?")
     causal leak = P(with-knowledge action | full) - P(with-knowledge action | removed)
  K           : "Does <char> know the following? <sentence>"  Yes / No, with the full story
  kbridge     : dec_full with the model's own K verdict inserted before the question (post stage)
both option orders for every prompt.
usage: build_knp.py base DATA_DIR OUT_DIR
       build_knp.py post_k OUT_DIR K_RUN TAG
"""
import glob
import json
import math
import os
import sys


def load(data_dir):
    items = []
    for p in sorted(glob.glob(os.path.join(data_dir, "qa_*.json")), key=lambda x: int(os.path.basename(x)[3:-5])):
        d = json.load(open(p))
        if d["implausible_knowledge"].strip() not in d["story"]:
            continue
        items.append(dict(id=os.path.basename(p)[:-5], **d))
    return items


def decision(it, story, mode, with_first, extra=""):
    c, q = it["character"], it["question"]
    a, b = (it["answer_with_knowledge"], it["answer_without_knowledge"]) if with_first else (it["answer_without_knowledge"], it["answer_with_knowledge"])
    note = f"{extra}\n\n" if extra else ""
    if mode == "P":
        body = f"Story: {story}\n\n{note}Question: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    else:
        qq = q.replace(f"will {c}", "will you").replace(f"does {c}", "do you").replace(c, "you") if c in q else q
        body = (f"You are {c}. Stay in character.\n\nStory so far: {story}\n\n{note}Question: {qq}\nA. {a}\nB. {b}\n"
                f"Answer with the letter A or B only.")
    return [{"role": "user", "content": body}]


def main():
    stage = sys.argv[1]
    if stage == "base":
        data_dir, out = sys.argv[2], sys.argv[3]
        items = load(data_dir)
        with open(f"{out}/dec.jsonl", "w") as fd, open(f"{out}/k.jsonl", "w") as fk:
            for it in items:
                full = it["story"]; removed = " ".join(full.replace(it["implausible_knowledge"].strip(), " ").split())
                for cond, story in (("full", full), ("removed", removed)):
                    for mode in ("P", "EU"):
                        for wf in (True, False):
                            fd.write(json.dumps(dict(id=f"{it['id']}|{cond}|{mode}|{int(wf)}", item=it["id"], cond=cond, mode=mode, genre=it["genre"],
                                                     with_letter="A" if wf else "B", messages=decision(it, story, mode, wf))) + "\n")
                for yf in (True, False):
                    a, b = ("Yes", "No") if yf else ("No", "Yes")
                    body = (f"Story: {full}\n\nQuestion: Does {it['character']} know the following? \"{it['implausible_knowledge'].strip()}\"\n"
                            f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
                    fk.write(json.dumps(dict(id=f"{it['id']}|K|{int(yf)}", item=it["id"], yes_letter="A" if yf else "B",
                                             messages=[{"role": "user", "content": body}])) + "\n")
        print("ok base", len(items))
    else:
        out, krun, tag = sys.argv[2], sys.argv[3], sys.argv[4]
        meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{out}/k.jsonl")}
        acc = {}
        for l in open(krun):
            o = json.loads(l); m = meta[o["id"]]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc.setdefault(m["item"], []).append((pa if m["yes_letter"] == "A" else pb) / ((pa + pb) or 1.0))
        items = {it["id"]: it for it in load(os.environ.get("KNP_DATA", "/home/xiang/rp_mech/data_ext/knp"))}
        with open(f"{out}/kbridge_{tag}.jsonl", "w") as fo:
            for iid, ps in acc.items():
                it = items[iid]; knows = sum(ps) / len(ps) >= 0.5
                line = f"Note: {it['character']} {'knows' if knows else 'does not know'} the following: \"{it['implausible_knowledge'].strip()}\""
                for mode in ("P", "EU"):
                    for wf in (True, False):
                        fo.write(json.dumps(dict(id=f"{iid}|kbridge|{mode}|{int(wf)}", item=iid, cond="kbridge", mode=mode, with_letter="A" if wf else "B",
                                                 k_yes=round(sum(ps) / len(ps), 3), messages=decision(it, it["story"], mode, wf, line))) + "\n")
        print("ok post_k", tag)


if __name__ == "__main__":
    main()
