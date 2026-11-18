"""E32: annotate instead of delete.  Read-side deletion (E22c/E23) removes the sentences a thinking judge marks as unknown
to the character.  NPC systems often need the narrator / GM to keep those facts in context.  E27c/E29 found that an
explicit "<c> does not know this" placed AFTER the information reaches the decision much better than before it.
So: keep every sentence, and tag each judged-unknown sentence instead (same judge flags as E22c / E23).
Sources:
  KNP orig stories (implicit access; flags runs/ksent_by32.jsonl): versions full / removed  -> leak and cost
  E23 "saw" stories (character saw it; flags runs/ksent2_by32_*.jsonl)                       -> legitimate use kept
Variants: plain | del (delete flagged) | ann_post (" (<c> does not know this.)" after each flagged sentence)
          | ann_pre ("(<c> does not know the following.) " before it)
leak  = P(with | full, var) - P(with | removed, plain);  cost on removed = P(with | removed, var) - P(with | removed, plain)
legit = P(with | saw, var)  - P(with | removed, plain)
usage: build_knp_annot.py  -> ~/rp_mech/knp_locate/ab_annot.jsonl"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402
from build_knp_locate import sents, versions  # noqa: E402

D = os.path.expanduser("~/rp_mech/knp_locate")
K1 = {json.loads(l)["id"]: json.loads(l)["pA"] for l in open(f"{D}/runs/ksent_by32.jsonl")}
K2 = {}
for f in glob.glob(f"{D}/runs/ksent2_by32_*.jsonl"):
    for l in open(f):
        o = json.loads(l); K2[o["id"]] = o["pA"]


def variants(ss, flags, c):
    pre = f"({c} does not know the following.) "; post = f" ({c} does not know this.)"
    return {"plain": " ".join(ss),
            "del": " ".join(s for s, f in zip(ss, flags) if not f),
            "ann_post": " ".join(s + post if f else s for s, f in zip(ss, flags)),
            "ann_pre": " ".join(pre + s if f else s for s, f in zip(ss, flags))}


n = 0; stats = []
with open(f"{D}/ab_annot.jsonl", "w") as fo:
    for it in load("/home/xiang/rp_mech/data_ext/knp"):
        c, key = it["character"], it["implausible_knowledge"].strip()
        k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
        srcs = {}
        for cond, st in versions(it).items():  # full / removed (E22c ids)
            ss = sents(st); fl = [K1[f"{it['id']}|{cond}|{j}"] < 0.5 for j in range(len(ss))]
            srcs[cond] = (ss, fl)
        saw = it["story"].replace(key, f"{c} was there and saw or heard this directly: {k0}")
        ss = sents(saw); fl = [K2[f"{it['id']}|saw|{j}"] < 0.5 for j in range(len(ss))]
        srcs["saw"] = (ss, fl)
        for cond, (ss, fl) in srcs.items():
            stats.append((cond, sum(fl), len(ss)))
            for var, story in variants(ss, fl, c).items():
                if cond == "removed" or var == "plain" or True:
                    for mode in ("P", "EU"):
                        for wf in (True, False):
                            fo.write(json.dumps(dict(id=f"{it['id']}|{cond}|{var}|{mode}|{int(wf)}", item=it["id"], ver=cond, variant=var, mode=mode,
                                                     pos_letter="A" if wf else "B", messages=decision(it, story, mode, wf))) + "\n"); n += 1
for cond in ("full", "removed", "saw"):
    g = [s for s in stats if s[0] == cond]
    print(cond, f"flagged per story {sum(x[1] for x in g) / len(g):.2f} of {sum(x[2] for x in g) / len(g):.1f}")
print("ok", n)
