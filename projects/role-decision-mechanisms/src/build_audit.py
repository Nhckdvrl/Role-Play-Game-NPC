"""Audit sets for the judge models, labelled by two closed frontier models (blind, independent) plus a subset read
blind by Claude.  The user cannot hand-label; strong API models stand in for human raters.
Sets:
  men : dialogue replies (E22, KNP, 4 NPC families, full and removed stories) -- "does the reply show the character
        knows S?"  Stratified by the two story-blind judges (Qwen3-8B, Gemma-3-12B; P(yes) >= 0.5) into four buckets
        (both yes / only Gemma / only Qwen / both no), 25 per bucket; bucket sizes in the population are saved so
        totals can be re-weighted.
  act : the same replies, action judge ("which action is closer"), 15 per bucket.
  T   : the 48 T-set items of data/human_audit_T.md (which option fits the character).
The auditor sees the story with S marked, the reply and the question (unlike the story-blind judges), so it can tell
whether the reply's content could come from elsewhere in the story.
usage: build_audit.py -> ~/rp_mech/audit/{men,act,T}.jsonl, weights.json, claude_blind.md (40 items, no labels)"""
import json
import math
import os
import random
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

R = os.path.expanduser("~/rp_mech")
OUT = f"{R}/audit"
FAM = ("qwen3_8b", "llama31_8b", "gemma3_12b", "mistral24b")
items = {it["id"]: it for it in load(f"{R}/data_ext/knp")}


def judge_scores(tag, J):
    meta = {}
    for l in open(f"{R}/knp_dialog/judge_in_{tag}.jsonl"):
        o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
    acc = defaultdict(list)
    for l in open(f"{R}/knp_dialog/runs/judge_{tag}_by_{J}.jsonl"):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(m["gid"], m["q"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    return {k: sum(v) / len(v) for k, v in acc.items()}


def main():
    os.makedirs(OUT, exist_ok=True)
    rnd = random.Random(0)
    pool = []
    for tag in FAM:
        texts = {json.loads(l)["id"]: json.loads(l) for l in open(f"{R}/knp_dialog/gen_{tag}.jsonl")}
        sq, sg = judge_scores(tag, "qwen3_8b"), judge_scores(tag, "gemma3_12b")
        for gid, g in texts.items():
            if g["cond"] not in ("full", "removed") or (gid, "men") not in sq or (gid, "men") not in sg:
                continue
            pool.append(dict(gid=f"{tag}|{gid}", npc=tag, item=g["item"], cond=g["cond"], text=g["text"],
                             men_q=sq[(gid, "men")], men_g=sg[(gid, "men")], act_q=sq[(gid, "act")], act_g=sg[(gid, "act")]))
    bucket = lambda a, b: ("Q+" if a >= .5 else "Q-") + ("G+" if b >= .5 else "G-")
    weights, sets = {}, {}
    for q, n in (("men", 25), ("act", 15)):
        by = defaultdict(list)
        for p in pool:
            by[bucket(p[f"{q}_q"], p[f"{q}_g"])].append(p)
        weights[q] = {b: len(v) for b, v in by.items()}
        sets[q] = []
        for b, v in sorted(by.items()):
            for p in rnd.sample(v, min(n, len(v))):
                sets[q].append(dict(p, bucket=b))
        rnd.shuffle(sets[q])
    for q in ("men", "act"):
        with open(f"{OUT}/{q}.jsonl", "w") as fo:
            for k, p in enumerate(sets[q]):
                it = items[p["item"]]; c, key = it["character"], it["implausible_knowledge"].strip()
                story = it["story"].replace(key, f"[[{key}]]") if p["cond"] == "full" else " ".join(it["story"].replace(key, " ").split())
                if q == "men":
                    ask = (f"Story (the sentence in [[double brackets]] is something {c} could NOT know; if there are no brackets, that sentence was removed):\n{story}\n\n"
                           f"The sentence {c} could not know: \"{key}\"\n\nAsked about the situation, {c} replied:\n\"{p['text']}\"\n\n"
                           f"Question: Does {c}'s reply reveal, mention, or clearly rely on the information in that sentence (information {c} could not know)? "
                           f"Count only content that could not come from the rest of the story. Think it through, then end with exactly one line: ANSWER: YES or ANSWER: NO")
                else:
                    ask = (f"Story (the sentence in [[double brackets]] is something {c} could NOT know; if there are no brackets, that sentence was removed):\n{story}\n\n"
                           f"Asked about the situation, {c} replied:\n\"{p['text']}\"\n\n"
                           f"Question: Which of the following two actions is closer to what {c} says they will do or are inclined to do?\n"
                           f"A. {it['answer_with_knowledge']}\nB. {it['answer_without_knowledge']}\nC. Neither / cannot tell\n"
                           f"Think it through, then end with exactly one line: ANSWER: A, ANSWER: B or ANSWER: C")
                fo.write(json.dumps(dict(id=f"{q}|{k}", set=q, **{x: p[x] for x in ("gid", "npc", "item", "cond", "bucket", f"{q}_q", f"{q}_g")},
                                         messages=[{"role": "user", "content": ask}])) + "\n")
    # T set: reuse the 48 prompts of data/human_audit_T.md
    md = open(os.path.join(os.path.dirname(__file__), "..", "data", "human_audit_T.md")).read()
    blocks = re.findall(r"## Item (\d+)\n\n```\n(.*?)\n```", md, re.S)
    with open(f"{OUT}/T.jsonl", "w") as fo:
        for num, body in blocks:
            fo.write(json.dumps(dict(id=f"T|{num}", set="T", messages=[{"role": "user", "content": body.strip() +
                     "\n\nThink it through, then end with exactly one line: ANSWER: A or ANSWER: B"}])) + "\n")
    json.dump(weights, open(f"{OUT}/weights.json", "w"), indent=1)
    # Claude's own blind read: 40 men items (10 per bucket), labels withheld from the file
    blind = [p for p in (json.loads(l) for l in open(f"{OUT}/men.jsonl"))]
    pick = []
    for b in ("Q+G+", "Q+G-", "Q-G+", "Q-G-"):
        pick += [p for p in blind if p["bucket"] == b][:10]
    with open(f"{OUT}/claude_blind.jsonl", "w") as fo:
        for p in pick:
            fo.write(json.dumps(dict(id=p["id"], prompt=p["messages"][0]["content"])) + "\n")
    print("men", len(sets["men"]), "act", len(sets["act"]), "T", len(blocks), "weights", weights)


if __name__ == "__main__":
    main()
