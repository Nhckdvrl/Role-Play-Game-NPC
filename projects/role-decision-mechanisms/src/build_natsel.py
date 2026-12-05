"""Perspective selection in natural narratives (MV and KNP): each character question is paired with an informed question that
keeps the story, the wrapper and the two options and changes only the question, so that it asks what the character would do
knowing every event of the story.  The character question needs the character's view; the informed question needs the world.

  W1 (no marker):  "Suppose {c} knew everything that has happened in the story. {question, will -> would}"
  W2 (marked):     "(Out of character.) If {c} had seen and heard every event in the story, {question, will -> would}"

MV: versions full / flipfull (access flipped), modes P (third person) and EU (in role), both option orders.
KNP: versions orig (the character cannot know the sentence) and saw (the character saw it), third-person question (DP-none).
usage: build_natsel.py SPLIT   (dev | test)   ->  ~/rp_mech/natsel/{SPLIT}_mv.jsonl, {SPLIT}_knp.jsonl
"""
import copy
import json
import os
import re
import sys

H = os.path.expanduser
OUT = H("~/rp_mech/natsel")
WQ = {"W1": "Suppose {c} knew everything that has happened in the story. {q}",
      "W2": "(Out of character.) If {c} had seen and heard every event in the story, {q}"}


def informed(q, c, k):
    q2 = re.sub(r"\bwill\b", "would", q, count=1)
    if k == "W2":
        q2 = q2[0].lower() + q2[1:]
    return WQ[k].format(c=c, q=q2)


def swap_question(msgs, newq):
    """replace the question line (the line before the options) of the last user turn; drop role tags such as
    '(about what you, X, will do)' because the informed question is asked about the character from outside the role"""
    m = copy.deepcopy(msgs); u = m[-1]["content"]
    i = u.rfind("\nA. ")
    j = u.rfind("\n", 0, i)            # start of the question line
    line = u[j + 1:i]
    lab = "Question: " if line.startswith("Question") else ""
    m[-1]["content"] = u[:j + 1] + lab + newq + u[i:]
    return m, line


def question_text(line):
    return line.split(": ", 1)[1] if line.startswith("Question") else line


def build_mv(split):
    src = "dev" if split == "dev" else "test"
    names = {}
    for l in open(H("~/rp_mech/mv/mv_clean.jsonl")):
        r = json.loads(l)
        for p in r["probes"]:
            names[(r["id"], p["pid"])] = p["character"]
    rows = []
    for fn in ("base", "flip"):
        for l in open(H(f"~/rp_mech/method/{src}/{fn}.jsonl")):
            r = json.loads(l)
            if r["ver"] not in ("full", "flipfull"):
                continue
            c = names[(r["story"], r["pid"])]
            knows = (r["correct"] == "with") == (r["ver"] == "full")
            base = dict(story=r["story"], pid=r["pid"], ver=r["ver"], mode=r["mode"], wf=r["id"].split("|")[-1], knows=knows)
            rows.append(dict(id=f"mv|{r['id']}|C", qt="C", messages=r["messages"], **base))
            for k in WQ:
                _, line = swap_question(r["messages"], "")
                m, _ = swap_question(r["messages"], informed(question_text(line), c, k))
                rows.append(dict(id=f"mv|{r['id']}|{k}", qt=k, messages=m, **base))
    return rows


def build_knp(split):
    f = H(f"~/rp_mech/method/knp_{split}/prompts.jsonl")
    K = [json.loads(l) for l in open(f)]
    names = {}
    for r in K:
        if r["q"] == "K-ref":
            mm = re.search(r"Question: Does (\w+) know", r["messages"][-1]["content"])
            if mm:
                names[r["item"]] = mm.group(1)
    rows = []
    for r in K:
        if r["q"] != "DP-none" or r["ver"] not in ("orig", "saw") or r["item"] not in names:
            continue
        c = names[r["item"]]; knows = r["ver"] == "saw"
        base = dict(item=r["item"], ver=r["ver"], pos_letter=r["pos_letter"], knows=knows)
        rows.append(dict(id=f"knp|{r['id']}|C", qt="C", messages=r["messages"], **base))
        for k in WQ:
            _, line = swap_question(r["messages"], "")
            m, _ = swap_question(r["messages"], informed(question_text(line), c, k))
            rows.append(dict(id=f"knp|{r['id']}|{k}", qt=k, messages=m, **base))
    return rows


if __name__ == "__main__":
    split = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
    for name, rows in (("mv", build_mv(split)), ("knp", build_knp(split))):
        with open(f"{OUT}/{split}_{name}.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        print(split, name, len(rows), sum(r["qt"] == "C" for r in rows))
