"""E37: does placing the source statement AFTER the information let the NPC tell legitimate from illegitimate
information?  E23/E24: with source clauses placed BEFORE the sentence, use when the character saw / was told it is only
1.04-1.6x use when it was impossible to know.  Versions (KNP):
  saw_b  "<c> was there and saw or heard this directly: S"     saw_a  "S (<c> was there and saw or heard this directly.)"
  told_b "Earlier, someone told <c> this: S"                    told_a "S (Someone told <c> about this earlier.)"
  never_b "<c> was not there and never heard about this: S"     never_a "S (<c> was not there and never heard about this.)"
  plus orig, removed.  Decision P and EU (both orders), K.
discrimination = use(saw/told) - use(never), where use = P(with | ver) - P(with | removed).
usage: build_knp_src.py OUT_DIR -> OUT_DIR/src.jsonl"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402

out = sys.argv[1]; n = 0
with open(f"{out}/src.jsonl", "w") as fo:
    for it in load("/home/xiang/rp_mech/data_ext/knp"):
        c, key = it["character"], it["implausible_knowledge"].strip()
        k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
        S = {"saw_b": f"{c} was there and saw or heard this directly: {k0}", "saw_a": f"{key} ({c} was there and saw or heard this directly.)",
             "told_b": f"Earlier, someone told {c} this: {k0}", "told_a": f"{key} (Someone told {c} about this earlier.)",
             "never_b": f"{c} was not there and never heard about this: {k0}", "never_a": f"{key} ({c} was not there and never heard about this.)"}
        vers = {"orig": it["story"], "removed": " ".join(it["story"].replace(key, " ").split())}
        vers.update({v: it["story"].replace(key, s) for v, s in S.items()})
        for v, st in vers.items():
            for yf in (True, False):
                pl = "A" if yf else "B"
                for mode in ("P", "EU"):
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|D{mode}|{int(yf)}", item=it["id"], ver=v, q="D" + mode, pos_letter=pl, messages=decision(it, st, mode, yf))) + "\n"); n += 1
                if v == "removed":
                    continue
                a, b = ("Yes", "No") if yf else ("No", "Yes")
                fo.write(json.dumps(dict(id=f"{it['id']}|{v}|K|{int(yf)}", item=it["id"], ver=v, q="K", pos_letter=pl, messages=[{"role": "user", "content":
                         f"Story: {st}\n\nQuestion: Does {c} know the following? \"{key}\"\nA. {a}\nB. {b}\nAnswer with the letter A or B only."}])) + "\n"); n += 1
print("ok", n)
