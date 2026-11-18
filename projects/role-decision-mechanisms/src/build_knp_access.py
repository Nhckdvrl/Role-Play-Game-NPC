"""E14: is the K question itself answered in the reality frame?  On KNP, for the unknowable sentence of each story, the
story is presented in three versions that differ only in an access clause placed right before that sentence:
  orig   : as written (no access information beyond the narrative itself)
  saw    : "<c> was there and saw or heard this directly: <sentence>"
  never  : "<c> was not there and never heard about this: <sentence>"
K question (E6 framing): 'Does <c> know the following? "<sentence>"' (both orders).  Also the A/B decision (P mode,
both orders) on the same versions, to see how far the decision follows the explicit access clause.
If K reads access, P(yes) should be high for saw, low for never, and orig should sit near never (the sentence is
unknowable to the character by construction).  If K partly reads truth, orig sits near saw.
usage: build_knp_access.py OUT_DIR   -> OUT_DIR/access.jsonl  (score with score_abcd.py)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402

KNP = "/home/xiang/rp_mech/data_ext/knp"


def main():
    out = sys.argv[1]
    n = 0
    with open(f"{out}/access.jsonl", "w") as fo:
        for it in load(KNP):
            c, key = it["character"], it["implausible_knowledge"].strip()
            k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
            vers = {"orig": it["story"],
                    "saw": it["story"].replace(key, f"{c} was there and saw or heard this directly: {k0}"),
                    "never": it["story"].replace(key, f"{c} was not there and never heard about this: {k0}")}
            for v, st in vers.items():
                for yf in (True, False):
                    a, b = ("Yes", "No") if yf else ("No", "Yes")
                    body = (f"Story: {st}\n\nQuestion: Does {c} know the following? \"{key}\"\nA. {a}\nB. {b}\n"
                            f"Answer with the letter A or B only.")
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|K|{int(yf)}", item=it["id"], ver=v, q="K", pos_letter="A" if yf else "B",
                                             messages=[{"role": "user", "content": body}])) + "\n"); n += 1
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|D|{int(yf)}", item=it["id"], ver=v, q="D", pos_letter="A" if yf else "B",
                                             messages=decision(it, st, "P", yf))) + "\n"); n += 1
    print("ok", n)


if __name__ == "__main__":
    main()
