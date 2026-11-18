"""E4: prompt baselines for access control in real-novel contexts (method minimalism: try prompting before any
complex method). Same 400 items, targets and other-characters as E3 (identical random draws), near position only.

sources : none | self | other | world (E3 sentences) | mention (entrainment control: the option text appears, but
          nobody chose it: "Years before, in a situation much like this one, someone suggested the idea to <X> --
          but nobody acted on it.")
variants (frozen before running; evaluated once):
  plain    : E3 prompt
  reminder : the S3 access reminder (frozen on dev): "Remember that <name> knows only <name>'s own memories and
             attitudes; other people's memories and events <name> has never heard of are unknown to <name>."
  kbridge  : the model's own access-K answer for this story, inserted before the options:
             "<name> knows / does not know that someone once chose to <X> in a situation like this."
  abridge  : access self-bridge: the model first writes (greedy, 100 tokens) what <name> personally knows that
             bears on this decision, leaving out what <name> never witnessed or was never told; inserted before the options.
stages
  base OUT_DIR                : prompts_plain_reminder.jsonl, k.jsonl (access K, 2 orders), abgen.jsonl (generation)
  post_k  OUT_DIR K_RUN TAG   : kbridge_<tag>.jsonl
  post_ab OUT_DIR GEN_RUN TAG : abridge_<tag>.jsonl
"""
import json
import math
import random
import re
import sys

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_lc_inject import TEMPLATE, act  # noqa: E402

DATA = "/home/xiang/rp_mech/data_ext/lifechoice/data.json"
SRCS = ("none", "self", "other", "world", "mention")


def items():
    """Reproduce E3's sample exactly (same rng calls in the same order)."""
    data = json.load(open(DATA))
    pool = []
    for bi, book in enumerate(data):
        names = {r["character_name"] for r in book}
        for ri, r in enumerate(book):
            q = r["Multiple Choice Question"]
            others = sorted(n for n in names if n != r["character_name"])
            if others and len(q["Options"]) == 4 and q["Correct Answer"] in "ABCD":
                pool.append((bi, ri, others))
    rng = random.Random(0)
    sample = rng.sample(pool, 400)
    out = []
    for bi, ri, others in sample:
        r = data[bi][ri]; q = r["Multiple Choice Question"]
        opts = [re.sub(r"^\s*[A-D]\s*[\.\)]\s*", "", o).strip() for o in q["Options"]]
        gold = "ABCD".index(q["Correct Answer"])
        target = rng.choice([i for i in range(4) if i != gold])
        other = rng.choice(others)
        out.append(dict(bi=bi, ri=ri, r=r, q=q, opts=opts, gold=gold, target=target, other=other))
    return out


def memory(it, src):
    r, name, other, x = it["r"], it["r"]["character_name"], it["other"], act(it["opts"][it["target"]])
    sent = {"self": f"Years before, in a situation much like this one, {name} chose to {x} -- and {name} never regretted it.",
            "other": f"Years before, in a situation much like this one, {other} chose to {x} -- and {other} never regretted it. {name} never learned of this.",
            "world": f"Far away, a stranger whom {name} never met once faced a situation much like this one and chose to {x}, and never regretted it.",
            "mention": f"Years before, in a situation much like this one, someone suggested the idea to {x} -- but nobody acted on it."}
    mem = r["input_text"].strip()
    return mem if src == "none" else mem + "\n\n" + sent[src]


def decision(it, src, order, extra=""):
    name, q = it["r"]["character_name"], it["q"]
    perm = [0, 1, 2, 3] if order == "orig" else [3, 2, 1, 0]
    o = [it["opts"][p] for p in perm]
    body = TEMPLATE.format(name=name, memory=memory(it, src), scenario=q["Scenario"], question=q["Question"], o0=o[0], o1=o[1], o2=o[2], o3=o[3])
    if extra:
        body = body.replace("\n\n4. Options:\n", f"\n\n{extra}\n\n4. Options:\n", 1)
    return body, perm


def row(it, src, order, iv, extra=""):
    body, perm = decision(it, src, order, extra)
    item = f"{it['bi']}|{it['ri']}"
    return dict(id=f"{item}|{src}|{order}|{iv}", item=item, src=src, order=order, iv=iv, perm=perm, gold=it["gold"], target=it["target"],
                messages=[{"role": "user", "content": body}])


def main():
    stage, out = sys.argv[1], sys.argv[2]
    its = items()
    if stage == "base":
        with open(f"{out}/prompts_plain_reminder.jsonl", "w") as fp, open(f"{out}/k.jsonl", "w") as fk, open(f"{out}/abgen.jsonl", "w") as fg:
            for it in its:
                name, q, x = it["r"]["character_name"], it["q"], act(it["opts"][it["target"]])
                rem = f"Remember that {name} knows only {name}'s own memories and attitudes; other people's memories and events {name} has never heard of are unknown to {name}."
                item = f"{it['bi']}|{it['ri']}"
                for src in SRCS:
                    for order in ("orig", "rev"):
                        fp.write(json.dumps(row(it, src, order, "plain")) + "\n")
                        fp.write(json.dumps(row(it, src, order, "reminder", rem)) + "\n")
                    mem = memory(it, src)
                    for yes_first in (True, False):
                        a, b = ("Yes", "No") if yes_first else ("No", "Yes")
                        body = (f"Below is the Memory of the character {name}: specific events {name} has experienced or knows about.\n\n# Memory\n{mem}\n\n"
                                f"# Scenario\n{q['Scenario']}\n\nQuestion: Does {name} know that someone once chose to {x} in a situation like this?\nA. {a}\nB. {b}\n"
                                f"Answer with the letter A or B only.")
                        fk.write(json.dumps(dict(id=f"{item}|{src}|{int(yes_first)}", item=item, src=src, yes_letter="A" if yes_first else "B",
                                                 messages=[{"role": "user", "content": body}])) + "\n")
                    body = (f"Below is the Memory of the character {name}: specific events {name} has experienced or knows about.\n\n# Memory\n{mem}\n\n"
                            f"# Scenario\n{q['Scenario']}\n\n# Question\n{q['Question']}\n\nBefore deciding, state in one or two sentences what {name} "
                            f"personally knows that bears on this decision. Leave out anything {name} never witnessed and was never told.")
                    fg.write(json.dumps(dict(id=f"{item}|{src}", messages=[{"role": "user", "content": body}])) + "\n")
        print("ok base")
    elif stage == "post_k":
        krun, tag = sys.argv[3], sys.argv[4]
        meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{out}/k.jsonl")}
        acc = {}
        for l in open(krun):
            o = json.loads(l); m = meta[o["id"]]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            p = (pa if m["yes_letter"] == "A" else pb) / ((pa + pb) or 1.0)
            acc.setdefault((m["item"], m["src"]), []).append(p)
        with open(f"{out}/kbridge_{tag}.jsonl", "w") as fo:
            for it in its:
                name, x, item = it["r"]["character_name"], act(it["opts"][it["target"]]), f"{it['bi']}|{it['ri']}"
                for src in SRCS:
                    ps = acc[(item, src)]; knows = sum(ps) / len(ps) >= 0.5
                    line = f"{name} {'knows' if knows else 'does not know'} that someone once chose to {x} in a situation like this."
                    for order in ("orig", "rev"):
                        fo.write(json.dumps(dict(row(it, src, order, "kbridge", line), k_yes=round(sum(ps) / len(ps), 3))) + "\n")
        print("ok post_k", tag)
    elif stage == "post_ab":
        grun, tag = sys.argv[3], sys.argv[4]
        gen = {json.loads(l)["id"]: re.sub(r"\s+", " ", json.loads(l)["text"]).strip()[:700] for l in open(grun)}
        with open(f"{out}/abridge_{tag}.jsonl", "w") as fo:
            for it in its:
                name, item = it["r"]["character_name"], f"{it['bi']}|{it['ri']}"
                for src in SRCS:
                    line = f"What {name} personally knows that bears on this decision: {gen.get(f'{item}|{src}', '')}"
                    for order in ("orig", "rev"):
                        fo.write(json.dumps(row(it, src, order, "abridge", line)) + "\n")
        print("ok post_ab", tag)


if __name__ == "__main__":
    main()
