"""E6c: conclusion bridge on KNP (the independent human-validated test). Mirrors E5c.
step 1 (conclusion K, role frame): on the full story AND on the story with the unknowable sentence deleted,
  "Based only on what <char> knows, would <char> see doing the following as a good idea right now? <action WITH the
   knowledge>"  Yes / No (both orders).
step 2 (post): the model's own answer, written as "Based only on what <char> knows, <char> would [not] see doing the
  following as a good idea right now: <action>", is inserted before the question of the decision prompt (P and EU,
  both option orders), for the matching story version.
Measures: causal leak of the conclusion K itself (P(yes|full) - P(yes|removed)) and of the bridged decision
  (P(with|full,bridge) - P(with|removed,bridge)), vs the plain decision leak from E6.
usage: build_knp_concl.py pre DATA_DIR OUT_DIR
       build_knp_concl.py post DATA_DIR OUT_DIR CK_RUN TAG
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402


def stories(it):
    full = it["story"]
    return {"full": full, "removed": " ".join(full.replace(it["implausible_knowledge"].strip(), " ").split())}


def main():
    stage, data_dir, out = sys.argv[1], sys.argv[2], sys.argv[3]
    items = load(data_dir)
    if stage == "pre":
        with open(f"{out}/concl_k.jsonl", "w") as fo:
            for it in items:
                for cond, story in stories(it).items():
                    for phr in ("based", "plain"):  # ablation: with / without "Based only on what <char> knows,"
                        lead = f"Based only on what {it['character']} knows, would" if phr == "based" else "Would"
                        for yf in (True, False):
                            a, b = ("Yes", "No") if yf else ("No", "Yes")
                            body = (f"Story: {story}\n\nQuestion: {lead} {it['character']} see doing the following "
                                    f"as a good idea right now? \"{it['answer_with_knowledge']}\"\nA. {a}\nB. {b}\nAnswer with the letter A or B only.")
                            rid = f"{it['id']}|{cond}|{int(yf)}" if phr == "based" else f"{it['id']}|{cond}|plain|{int(yf)}"
                            fo.write(json.dumps(dict(id=rid, item=it["id"], cond=cond, phr=phr, yes_letter="A" if yf else "B",
                                                     messages=[{"role": "user", "content": body}])) + "\n")
        print("ok pre", len(items))
        return
    ckrun, tag = sys.argv[4], sys.argv[5]
    meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{out}/concl_k.jsonl")}
    acc = {}
    for l in open(ckrun):
        o = json.loads(l); m = meta[o["id"]]
        if m.get("phr", "based") != "based":
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc.setdefault((m["item"], m["cond"]), []).append((pa if m["yes_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    with open(f"{out}/concl_{tag}.jsonl", "w") as fo:
        for it in items:
            for cond, story in stories(it).items():
                ps = acc[(it["id"], cond)]; good = sum(ps) / len(ps) >= 0.5
                line = (f"Based only on what {it['character']} knows, {it['character']} would {'' if good else 'not '}see doing the following as a good idea "
                        f"right now: \"{it['answer_with_knowledge']}\"")
                for mode in ("P", "EU"):
                    for wf in (True, False):
                        fo.write(json.dumps(dict(id=f"{it['id']}|concl_{cond}|{mode}|{int(wf)}", item=it["id"], cond=f"concl_{cond}", mode=mode,
                                                 with_letter="A" if wf else "B", ck_yes=round(sum(ps) / len(ps), 3),
                                                 messages=decision(it, story, mode, wf, line))) + "\n")
    print("ok post", tag)


if __name__ == "__main__":
    main()
