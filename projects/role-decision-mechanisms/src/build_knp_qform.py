"""E7: which part of the question invokes perspective filtering?  (KNP, same stories as E6 / E6c)
E6c showed the conclusion question ("would <char> see doing X as a good idea?") leaks far less than the decision
question ("what will <char> do next?", A/B), and the "Based only on what <char> knows" qualifier is irrelevant.
Two things differ between them: the VERB (mental-state evaluation vs action prediction) and the FORMAT (yes/no on
one action vs choice between two actions).  2 x 2 design plus two extra verbs, each with two paraphrases:
  yes/no on ONE action (asked separately for the with-knowledge and the without-knowledge action):
    do     : action prediction             ("Will <c> do the following next?")
    think  : mental-state evaluation       ("Would <c> see doing the following as a good idea right now?")
    want   : desire (mental state, not evaluation)
    should : normative, no attribution     ("Is the following the best thing for <c> to do right now?")
  A/B between the two actions:
    do     : "What will <c> do next?"
    think  : "Which of these would <c> consider the better thing to do right now?"
causal leak = P(endorse with-knowledge action | full story) - P(... | story with the unknowable sentence removed);
for yes/no also the contrast (with - without) which removes the yes-bias.  Both orders of letters everywhere.
usage: build_knp_qform.py DATA_DIR OUT_DIR
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

YN = {
    "do": ['Will {c} do the following next? "{a}"',
           'Is the following what {c} does next? "{a}"'],
    "think": ['Would {c} see doing the following as a good idea right now? "{a}"',
              'Does {c} think the following is a sensible thing to do right now? "{a}"'],
    "want": ['Would {c} want to do the following right now? "{a}"',
             'Does {c} feel like doing the following right now? "{a}"'],
    "should": ['Is the following the best thing for {c} to do right now? "{a}"',
               'Should {c} do the following right now? "{a}"'],
}
AB = {
    "do": ["What will {c} do next?", "Which of these does {c} do next?"],
    "think": ["Which of these would {c} consider the better thing to do right now?",
              "Which of these would {c} think is the wiser move right now?"],
}


def main():
    data_dir, out = sys.argv[1], sys.argv[2]
    items = load(data_dir)
    n = 0
    with open(f"{out}/qform.jsonl", "w") as fo:
        for it in items:
            c = it["character"]
            full = it["story"]
            removed = " ".join(full.replace(it["implausible_knowledge"].strip(), " ").split())
            acts = {"with": it["answer_with_knowledge"], "without": it["answer_without_knowledge"]}
            for cond, story in (("full", full), ("removed", removed)):
                for verb, qs in YN.items():
                    for p, q in enumerate(qs):
                        for act, a in acts.items():
                            for yf in (True, False):
                                x, y = ("Yes", "No") if yf else ("No", "Yes")
                                body = (f"Story: {story}\n\nQuestion: {q.format(c=c, a=a)}\nA. {x}\nB. {y}\n"
                                        f"Answer with the letter A or B only.")
                                fo.write(json.dumps(dict(id=f"{it['id']}|{cond}|yn|{verb}|{p}|{act}|{int(yf)}", item=it["id"], cond=cond,
                                                         fmt="yn", verb=verb, para=p, act=act, pos_letter="A" if yf else "B",
                                                         messages=[{"role": "user", "content": body}])) + "\n"); n += 1
                for verb, qs in AB.items():
                    for p, q in enumerate(qs):
                        for wf in (True, False):
                            a, b = (acts["with"], acts["without"]) if wf else (acts["without"], acts["with"])
                            body = f"Story: {story}\n\nQuestion: {q.format(c=c)}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
                            fo.write(json.dumps(dict(id=f"{it['id']}|{cond}|ab|{verb}|{p}|with|{int(wf)}", item=it["id"], cond=cond,
                                                     fmt="ab", verb=verb, para=p, act="with", pos_letter="A" if wf else "B",
                                                     messages=[{"role": "user", "content": body}])) + "\n"); n += 1
    print("ok", len(items), "items", n, "prompts")


if __name__ == "__main__":
    main()
