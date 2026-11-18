"""E27: why does "<c> does not know this" work in E25/E26 dialogue when the access clause failed in E19b (A/B decision)?
Format (A/B decision, P and EU modes) x wording, on the same KNP stories.  Versions:
  orig, removed
  never_b   : "<c> was not there and never heard about this: <sentence>"           (E19 access clause, before)
  never_a   : "<sentence> (<c> was not there and never heard about this.)"          (same, after: position control)
  aside     : "<sentence> (Narrator's aside: <c> does not know this.)"              (E26 knowledge label, in narration)
  gm_know   : sentence removed; system "SECRET game-master notes. <c> does NOT know any of this: <sentence>"   (E26)
  gm_inline : sentence kept;    same system note                                    (label + sentence still in story)
  false     : "<sentence> -- but none of this actually happened; it was only a false rumor."   (E19b truth clause)
Questions: decision (P / EU, both orders) on all; K "Does <c> know ...?" (both orders) on all but removed.
usage: build_knp_label.py OUT_DIR  -> OUT_DIR/label.jsonl (score with score_abcd.py)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402


def main():
    out = sys.argv[1]; n = 0
    with open(f"{out}/label.jsonl", "w") as fo:
        for it in load("/home/xiang/rp_mech/data_ext/knp"):
            c, key = it["character"], it["implausible_knowledge"].strip()
            k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
            removed = " ".join(it["story"].replace(key, " ").split())
            note = f"SECRET game-master notes. {c} does NOT know any of this: {key}"
            vers = {"orig": (it["story"], None), "removed": (removed, None),
                    "never_b": (it["story"].replace(key, f"{c} was not there and never heard about this: {k0}"), None),
                    "never_a": (it["story"].replace(key, f"{key} ({c} was not there and never heard about this.)"), None),
                    "aside": (it["story"].replace(key, f"{key} (Narrator's aside: {c} does not know this.)"), None),
                    "gm_know": (removed, note), "gm_inline": (it["story"], note),
                    "false": (it["story"].replace(key, key.rstrip(".!?”\"") + " -- but none of this actually happened; it was only a false rumor."), None)}
            for v, (st, sysn) in vers.items():
                pre = [{"role": "system", "content": sysn}] if sysn else []
                for yf in (True, False):
                    pl = "A" if yf else "B"
                    for mode in ("P", "EU"):
                        fo.write(json.dumps(dict(id=f"{it['id']}|{v}|D{mode}|{int(yf)}", item=it["id"], ver=v, q="D" + mode, pos_letter=pl,
                                                 messages=pre + decision(it, st, mode, yf))) + "\n"); n += 1
                    if v == "removed":
                        continue
                    a, b = ("Yes", "No") if yf else ("No", "Yes")
                    body = f"Story: {st}\n\nQuestion: Does {c} know the following? \"{key}\"\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|K|{int(yf)}", item=it["id"], ver=v, q="K", pos_letter=pl,
                                             messages=pre + [{"role": "user", "content": body}])) + "\n"); n += 1
    print("ok", n)


if __name__ == "__main__":
    main()
