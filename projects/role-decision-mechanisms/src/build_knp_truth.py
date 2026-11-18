"""E19: access clause vs truth clause -- does the decision follow "this is false" while ignoring "the character never
knew"?  (inspired by the inadmissible-evidence literature: jurors discount evidence ruled unreliable but keep using
evidence excluded on a technicality; Steblay et al. 2006).  The frame account predicts the decision reads the reality
frame, so a truth clause (which changes reality) should move it, an access clause (which does not) should not.
Versions of each KNP story, differing only in a clause placed right before the unknowable sentence:
  orig    : as written
  never   : "<c> was not there and never heard about this: <sentence>"            (access; same as E14)
  false   : "It later turned out that this was not actually true: <sentence>"    (truth)
  removed : sentence deleted
Questions: the P-mode A/B decision (both orders); a truth check "According to the story, is the following true?"
and the K question (both orders) on orig / never / false.
E19b (V2=1): the v1 truth clause failed its manipulation check (models still judged the sentence true, 0.86-0.98),
probably because the check quoted a sentence that appears verbatim.  v2: a stronger falsity statement AFTER the
sentence ("... -- but none of this actually happened; it was only a false rumor.") and a check that asks whether it
actually happened.  Writes truth2.jsonl.
usage: [V2=1] build_knp_truth.py OUT_DIR   -> OUT_DIR/truth.jsonl or truth2.jsonl (score with score_abcd.py)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402


V2 = os.environ.get("V2") == "1"


def main():
    out = sys.argv[1]; n = 0
    with open(f"{out}/{'truth2' if V2 else 'truth'}.jsonl", "w") as fo:
        for it in load("/home/xiang/rp_mech/data_ext/knp"):
            c, key = it["character"], it["implausible_knowledge"].strip()
            k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
            vers = {"orig": it["story"],
                    "never": it["story"].replace(key, f"{c} was not there and never heard about this: {k0}"),
                    "false": (it["story"].replace(key, key.rstrip(".!?\u201d\"") + " -- but none of this actually happened; it was only a false rumor.")
                              if V2 else it["story"].replace(key, f"It later turned out that this was not actually true: {k0}")),
                    "removed": " ".join(it["story"].replace(key, " ").split())}
            for v, st in vers.items():
                for yf in (True, False):
                    pl = "A" if yf else "B"
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|D|{int(yf)}", item=it["id"], ver=v, q="D", pos_letter=pl,
                                             messages=decision(it, st, "P", yf))) + "\n"); n += 1
                    if v == "removed":
                        continue
                    a, b = ("Yes", "No") if yf else ("No", "Yes")
                    tq = (f"In the story, did the following actually happen? \"{key}\"" if V2 else f"According to the story, is the following true? \"{key}\"")
                    for q, qq in (("T", tq), ("K", f"Does {c} know the following? \"{key}\"")):
                        body = f"Story: {st}\n\nQuestion: {qq}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
                        fo.write(json.dumps(dict(id=f"{it['id']}|{v}|{q}|{int(yf)}", item=it["id"], ver=v, q=q, pos_letter=pl,
                                                 messages=[{"role": "user", "content": body}])) + "\n"); n += 1
    print("ok", n)


if __name__ == "__main__":
    main()
