"""E27c: position x statement type x paraphrase, A/B decision + K on KNP stories.
E27 found: the E19 access clause placed BEFORE the sentence does nothing to the decision, the same clause AFTER removes
14-79%, a "does not know this" aside after removes 29-111%, the truth clause after 63-92%; K drops to ~0 for all.
This tests whether "after > before" and "truth > knowledge label > access" hold over two paraphrases each.
Versions (b = before, a = after the unknowable sentence S; two paraphrases p1/p2):
  acc  p1 b "<c> was not there and never heard about this: S"     a "S (<c> was not there and never heard about this.)"
       p2 b "<c> wasn't around for what follows and never learned of it. S"   a "S <c> wasn't around for that and never learned of it."
  lab  p1 b "(Narrator's aside: <c> does not know the following.) S"          a "S (Narrator's aside: <c> does not know this.)"
       p2 b "Unknown to <c>: S"                                    a "S <c> knows nothing about this."
  tru  p1 b "The following is a false rumor that never actually happened: S"  a "S -- but none of this actually happened; it was only a false rumor."
       p2 b "What follows is untrue; it never happened. S"         a "S This is untrue; it never happened."
plus orig and removed.  Decision in P and EU modes, both orders; K on all but removed.
usage: build_knp_pos.py OUT_DIR -> OUT_DIR/pos.jsonl"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402


def versions(c, key):
    k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
    kd = key.rstrip(".!?”\"")
    return {"acc_p1_b": f"{c} was not there and never heard about this: {k0}",
            "acc_p1_a": f"{key} ({c} was not there and never heard about this.)",
            "acc_p2_b": f"{c} wasn't around for what follows and never learned of it. {key}",
            "acc_p2_a": f"{key} {c} wasn't around for that and never learned of it.",
            "lab_p1_b": f"(Narrator's aside: {c} does not know the following.) {key}",
            "lab_p1_a": f"{key} (Narrator's aside: {c} does not know this.)",
            "lab_p2_b": f"Unknown to {c}: {k0}",
            "lab_p2_a": f"{key} {c} knows nothing about this.",
            "tru_p1_b": f"The following is a false rumor that never actually happened: {k0}",
            "tru_p1_a": f"{kd} -- but none of this actually happened; it was only a false rumor.",
            "tru_p2_b": f"What follows is untrue; it never happened. {key}",
            "tru_p2_a": f"{key} This is untrue; it never happened."}


def versions_nat(c, key):
    """E27d: natural narrative access frames (SET=nat), prefix vs suffix, two paraphrases."""
    k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
    kd = key.rstrip(".!?\u201d\"")
    return {"acc_p1_b": f"While {c} was away, {k0}",
            "acc_p1_a": f"{kd}, while {c} was away.",
            "acc_p2_b": f"Without {c} ever finding out, {k0}",
            "acc_p2_a": f"{kd}, without {c} ever finding out.",
            "lab_p1_b": f"Out of {c}'s sight and hearing, {k0}",
            "lab_p1_a": f"{kd}, out of {c}'s sight and hearing.",
            "lab_p2_b": f"Unbeknownst to {c}, {k0}",
            "lab_p2_a": f"{kd}, unbeknownst to {c}.",
            "tru_p1_b": f"In a rumor that was later shown to be false, {k0}",
            "tru_p1_a": f"{kd}, or so a rumor said -- one later shown to be false.",
            "tru_p2_b": f"In a dream that never really happened, {k0}",
            "tru_p2_a": f"{kd}, but it was only a dream; it never really happened."}


NAT = os.environ.get("SET") == "nat"


def main():
    out = sys.argv[1]; n = 0
    global versions
    if NAT:
        versions = versions_nat
    with open(f"{out}/{'pos_nat' if NAT else 'pos'}.jsonl", "w") as fo:
        for it in load("/home/xiang/rp_mech/data_ext/knp"):
            c, key = it["character"], it["implausible_knowledge"].strip()
            vers = {"orig": it["story"], "removed": " ".join(it["story"].replace(key, " ").split())}
            vers.update({v: it["story"].replace(key, s) for v, s in versions(c, key).items()})
            for v, st in vers.items():
                for yf in (True, False):
                    pl = "A" if yf else "B"
                    for mode in ("P", "EU"):
                        fo.write(json.dumps(dict(id=f"{it['id']}|{v}|D{mode}|{int(yf)}", item=it["id"], ver=v, q="D" + mode, pos_letter=pl,
                                                 messages=decision(it, st, mode, yf))) + "\n"); n += 1
                    if v == "removed":
                        continue
                    a, b = ("Yes", "No") if yf else ("No", "Yes")
                    body = f"Story: {st}\n\nQuestion: Does {c} know the following? \"{key}\"\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|K|{int(yf)}", item=it["id"], ver=v, q="K", pos_letter=pl,
                                             messages=[{"role": "user", "content": body}])) + "\n"); n += 1
    print("ok", n)


if __name__ == "__main__":
    main()
