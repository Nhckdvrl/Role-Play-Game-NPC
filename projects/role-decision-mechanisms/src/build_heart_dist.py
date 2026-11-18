"""E38: does a designer-given persona fade with distance (long NPC sessions)?  E31: moving the profile after the situation
changes little.  Here unrelated text (third-person KNP stories about other people, "Things you read earlier today")
is inserted between the profile and the situation.  Conditions (HEART four-option prompts, both rotations):
  nomem_f0, nomem_f12                 (baselines without / with filler)
  pre_f0 (= profile_sheet), pre_f4, pre_f12   (profile, then 4 / 12 filler stories, then situation)
  post_f12                            (filler, then profile, then situation: same length, profile close to the question)
gain = acc(cond) - acc(nomem with the same filler).
usage: build_heart_dist.py OUT_DIR -> OUT_DIR/hdist.jsonl (MAXLEN 12288)"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

out = sys.argv[1]
stories = [it["story"] for it in load("/home/xiang/rp_mech/data_ext/knp")]
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
prof = {(r["qid"], r["rot"]): r for r in rows if r["cond"] == "profile_sheet"}


def filler(k, seed):
    rnd = random.Random(seed)
    return "Things you read earlier today:\n" + "\n\n".join(rnd.sample(stories, k))


n = 0
with open(f"{out}/hdist.jsonl", "w") as fo:
    for r in rows:
        if r["cond"] != "nomem":
            continue
        p = prof[(r["qid"], r["rot"])]["messages"][0]["content"]
        c = r["messages"][0]["content"]
        intro = c[:c.index("\n\n")]; rest = c[c.index("\n\nSituation ("):]
        about = p[p.index("About you:"):p.index("\n\nSituation (")]
        seed = hash(r["qid"]) % 10 ** 6
        f4, f12 = filler(4, seed), filler(12, seed)
        vers = {"nomem_f0": c, "nomem_f12": f"{intro}\n\n{f12}{rest}",
                "pre_f0": p, "pre_f4": f"{intro}\n\n{about}\n\n{f4}{rest}", "pre_f12": f"{intro}\n\n{about}\n\n{f12}{rest}",
                "post_f12": f"{intro}\n\n{f12}\n\n{about}{rest}"}
        for v, txt in vers.items():
            fo.write(json.dumps(dict(r, id=f"{r['qid']}|{v}|{r['rot']}", cond=v, messages=[{"role": "user", "content": txt}])) + "\n"); n += 1
print("ok", n)
