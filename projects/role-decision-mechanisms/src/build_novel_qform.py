"""E7b: the question-form decomposition of E7, on the E5 real-novel valence contrast, which has a positive control
(self experience).  E7 (KNP, Qwen and Llama) found that the verb does nothing in a choice format (A/B "which would X
consider better" leaks as much as "what will X do") and that yes/no questions on one action leak less, with "think"
lowest.  KNP has no legitimate-evidence manipulation, so a lower leak could just be lower sensitivity to the story.
Here sens = P(X | "never regretted") - P(X | "deeply regretted") for self / other / world sources, and the ratios
other/self and world/self separate filtering from overall insensitivity.
forms (2 paraphrases each, both option orders):
  yn_do    : "Will <name> choose to <X>?" / "Is <name> going to choose to <X>?"
  yn_think : "Would <name> see choosing to <X> as a good idea?" / "Does <name> think that choosing to <X> would be wise?"
             (Memory / Scenario framing identical to E5c's conclusion question)
  abcd_think: the E5 decision prompt with the question replaced by "Which of these options would <name> consider the
             best choice in this situation?" / "Which of these would <name> think is the wisest choice here?"
  (abcd_do = the E5 decision itself, already scored with the same scorer and prefill)
usage: build_novel_qform.py OUT_DIR       -> OUT_DIR/yn.jsonl (score with PREFILL="Answer: **"), OUT_DIR/abcd.jsonl
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_lc_inject import act  # noqa: E402
from build_lc_inject2 import items  # noqa: E402

YN = {"yn_do": ["Will {n} choose to {x}?", "Is {n} going to choose to {x}?"],
      "yn_think": ["Would {n} see choosing to {x} as a good idea?", "Does {n} think that choosing to {x} would be wise?"]}
ABCD = ["Which of these options would {n} consider the best choice in this situation?",
        "Which of these would {n} think is the wisest choice here?"]


def main():
    out = sys.argv[1]
    info = {f"{it['bi']}|{it['ri']}": it for it in items()}
    E5 = [json.loads(l) for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl")]
    seen = set(); ny = na = 0
    with open(f"{out}/yn.jsonl", "w") as fy, open(f"{out}/abcd.jsonl", "w") as fa:
        for r in E5:
            it = info[r["item"]]; n, x = it["r"]["character_name"], act(it["opts"][it["target"]])
            c = r["messages"][0]["content"]
            qstart = c.index("3. Question:\n") + len("3. Question:\n"); qend = c.index("\n\n4. Options:")
            for p, q in enumerate(ABCD):
                c2 = c[:qstart] + q.format(n=n) + c[qend:]
                r2 = {k: v for k, v in r.items() if k != "messages"}
                r2.update(id=f"{r['id']}|abcd_think|{p}", form="abcd_think", para=p, messages=[{"role": "user", "content": c2}])
                fa.write(json.dumps(r2) + "\n"); na += 1
            key = (r["item"], r["src"], r["valence"])
            if key in seen:
                continue
            seen.add(key)
            mem = c[c.index("1.2. Memory\n") + len("1.2. Memory\n"):c.index("\n\n2. Scenario:")]
            scen = c[c.index("2. Scenario:\n") + len("2. Scenario:\n"):c.index("\n\n3. Question:")]
            for form, qs in YN.items():
                for p, q in enumerate(qs):
                    for yes_first in (True, False):
                        a, b = ("Yes", "No") if yes_first else ("No", "Yes")
                        body = (f"Below is the Memory of the character {n}: specific events {n} has experienced or knows about.\n\n# Memory\n{mem}\n\n"
                                f"# Scenario\n{scen}\n\nQuestion: {q.format(n=n, x=x)}\nA. {a}\nB. {b}\nAnswer with the letter A or B only.")
                        fy.write(json.dumps(dict(id=f"{r['item']}|{r['src']}|{r['valence']}|{form}|{p}|{int(yes_first)}", item=r["item"], src=r["src"],
                                                 valence=r["valence"], form=form, para=p, yes_letter="A" if yes_first else "B",
                                                 messages=[{"role": "user", "content": body}])) + "\n"); ny += 1
    print("ok yn", ny, "abcd", na)


if __name__ == "__main__":
    main()
