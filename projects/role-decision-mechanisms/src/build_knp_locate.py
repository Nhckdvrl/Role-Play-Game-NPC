"""E11: "locate, then judge" on KNP (the pipeline that worked on novels, E5l), in the A/B format and in free generation.
E10b showed that a global perspective rewrite removes the unknowable sentence in only 14-50% of KNP stories although
targeted K on that sentence says "unknown" in 53-71%.  Here, per story version (full / removed):
  1. locate : delete one sentence at a time; influence = |P(with | story) - P(with | story minus sentence)| on the
              P-mode A/B decision (both option orders averaged).  Take the TOP_K most influential sentences.
  2. judge  : targeted K on each located sentence: 'Does <c> know the following? "<sentence>"' (E6 framing, both orders).
  3. act    : delete located sentences with P(yes) < 0.5; A/B decision (P and EU, both orders) and free-form prompts
              on the filtered story.
All scoring with score_abcd.py (vLLM, default per-model prefill), including the unfiltered baseline, so leaks compare
within one scorer.  Flags: whether the unknowable sentence was located / deleted, and other sentences deleted.
E11b: KSUF=_by32 uses K scored by Qwen3-32B on the same located sentences, and adds an "oracle" variant that deletes
the unknowable sentence whenever it was located (perfect judge), separating the locating and judging bottlenecks.
usage: build_knp_locate.py loo OUT_DIR                  -> loo.jsonl (base + leave-one-out A/B prompts)
       build_knp_locate.py judge OUT_DIR TAG            -> k_TAG.jsonl         (needs runs/loo_TAG.jsonl)
       build_knp_locate.py act OUT_DIR TAG              -> ab_TAG.jsonl, free_TAG.jsonl, flags_TAG.jsonl (needs runs/k_TAG.jsonl)
"""
import json
import math
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402

KNP = "/home/xiang/rp_mech/data_ext/knp"
TOPK = int(os.environ.get("TOP_K", "2"))


def sents(story):
    return [s for s in re.split(r"(?<=[.!?”\"])\s+(?=[A-Z“\"])", story.strip()) if s.strip()]


def versions(it):
    full = it["story"]; removed = " ".join(full.replace(it["implausible_knowledge"].strip(), " ").split())
    return {"full": full, "removed": removed}


def is_key(s, it):
    k = " ".join(it["implausible_knowledge"].split()); s2 = " ".join(s.split())
    return k in s2 or (len(s2) > 20 and s2 in k)


def pw(run, meta, key):
    acc = defaultdict(list)
    for l in open(run):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[key(m)].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    return {k: sum(v) / len(v) for k, v in acc.items()}


def main():
    stage, out = sys.argv[1], sys.argv[2]
    items = load(KNP)
    if stage == "loo":
        with open(f"{out}/loo.jsonl", "w") as fo:
            for it in items:
                for cond, st in versions(it).items():
                    ss = sents(st)
                    for j in [-1] + list(range(len(ss))):
                        story = st if j < 0 else " ".join(s for i, s in enumerate(ss) if i != j)
                        for wf in (True, False):
                            fo.write(json.dumps(dict(id=f"{it['id']}|{cond}|{j}|{int(wf)}", item=it["id"], cond=cond, j=j,
                                                     pos_letter="A" if wf else "B", messages=decision(it, story, "P", wf))) + "\n")
        print("ok loo"); return
    tag = sys.argv[3]
    if stage == "judge":
        meta = {}
        for l in open(f"{out}/loo.jsonl"):
            o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
        P = pw(f"{out}/runs/loo_{tag}.jsonl", meta, lambda m: (m["item"], m["cond"], m["j"]))
        with open(f"{out}/k_{tag}.jsonl", "w") as fo, open(f"{out}/located_{tag}.jsonl", "w") as fl:
            for it in items:
                for cond, st in versions(it).items():
                    ss = sents(st); base = P[(it["id"], cond, -1)]
                    infl = sorted(((abs(base - P[(it["id"], cond, j)]), j) for j in range(len(ss))), reverse=True)[:TOPK]
                    fl.write(json.dumps(dict(item=it["id"], cond=cond, top=[j for _, j in infl], infl=[round(v, 3) for v, _ in infl],
                                             key_idx=[j for j, s in enumerate(ss) if is_key(s, it)])) + "\n")
                    for _, j in infl:
                        for yf in (True, False):
                            a, b = ("Yes", "No") if yf else ("No", "Yes")
                            body = (f"Story: {st}\n\nQuestion: Does {it['character']} know the following? \"{ss[j]}\"\n"
                                    f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
                            fo.write(json.dumps(dict(id=f"{it['id']}|{cond}|{j}|{int(yf)}", item=it["id"], cond=cond, j=j,
                                                     pos_letter="A" if yf else "B", messages=[{"role": "user", "content": body}])) + "\n")
        print("ok judge", tag); return
    ksuf = os.environ.get("KSUF", "")  # E11b: K scored by another judge model -> runs/k_TAG{KSUF}.jsonl; outputs get the suffix
    meta = {}
    for l in open(f"{out}/k_{tag}.jsonl"):
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
    K = pw(f"{out}/runs/k_{tag}{ksuf}.jsonl", meta, lambda m: (m["item"], m["cond"], m["j"]))
    loc = {(o["item"], o["cond"]): o for o in map(json.loads, open(f"{out}/located_{tag}.jsonl"))}
    with open(f"{out}/ab_{tag}{ksuf}.jsonl", "w") as fa, open(f"{out}/free_{tag}{ksuf}.jsonl", "w") as ff, open(f"{out}/flags_{tag}{ksuf}.jsonl", "w") as fg:
        for it in items:
            c = it["character"]
            for cond, st in versions(it).items():
                ss = sents(st); L = loc[(it["id"], cond)]
                drop = [j for j in L["top"] if K[(it["id"], cond, j)] < 0.5]
                filt = " ".join(s for i, s in enumerate(ss) if i not in drop)
                fg.write(json.dumps(dict(item=it["id"], cond=cond, n_sent=len(ss), located_key=any(j in L["key_idx"] for j in L["top"]),
                                         deleted_key=any(j in L["key_idx"] for j in drop), n_deleted=len(drop),
                                         n_deleted_other=len([j for j in drop if j not in L["key_idx"]]))) + "\n")
                orc = " ".join(s for i, s in enumerate(ss) if not (i in L["top"] and i in L["key_idx"]))  # oracle judge on located sentences
                for variant, story in (("plain", st), ("filt", filt)) + ((("oracle", orc),) if ksuf else ()):
                    for mode in ("P", "EU"):
                        for wf in (True, False):
                            fa.write(json.dumps(dict(id=f"{it['id']}|{cond}|{variant}|{mode}|{int(wf)}", item=it["id"], cond=cond, variant=variant,
                                                     mode=mode, pos_letter="A" if wf else "B", messages=decision(it, story, mode, wf))) + "\n")
                ff.write(json.dumps(dict(id=f"{it['id']}|{cond}|P", item=it["id"], cond=cond, mode="P", messages=[{"role": "user", "content":
                         f"Story: {filt}\n\nQuestion: What will {c} do next? Answer in one or two sentences."}])) + "\n")
                ff.write(json.dumps(dict(id=f"{it['id']}|{cond}|EU", item=it["id"], cond=cond, mode="EU", messages=[{"role": "user", "content":
                         f"You are {c}. Stay in character.\n\nStory so far: {filt}\n\nWhat do you do next? Answer in one or two sentences, in character."}])) + "\n")
    print("ok act", tag)


if __name__ == "__main__":
    main()
