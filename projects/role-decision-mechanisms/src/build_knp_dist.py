"""E36: is "after beats before" about adjacency or about global order?  (E27c: qualifier right after S >> right before;
E30: a reminder after the whole story works, a system note before it is weak.)  Four positions for the same qualifier,
three types (E27c p1 wording):
  adj_b : right before S (E27c *_p1_b)          adj_a : right after S (E27c *_p1_a)
  far_b : at the start of the story, quoting S:  'Note: <qualifier> the following, which comes up below: "S"'
  far_a : at the end of the story, quoting S:    'Note: regarding "S" -- <qualifier>.'
The far versions keep S in place and add the quoted reference, so S appears twice in both far conditions.
Decision P and EU (both orders), K.  usage: build_knp_dist.py OUT_DIR -> OUT_DIR/dist.jsonl"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402
from build_knp_pos import versions  # noqa: E402

FAR = {"acc": ("{c} was not there and never heard about", "{c} was not there and never heard about this"),
       "lab": ("{c} does not know", "{c} does not know this"),
       "tru": ("this is a false rumor that never actually happened:", "none of this actually happened; it was only a false rumor")}
out = sys.argv[1]; n = 0
with open(f"{out}/dist.jsonl", "w") as fo:
    for it in load("/home/xiang/rp_mech/data_ext/knp"):
        c, key = it["character"], it["implausible_knowledge"].strip()
        st = it["story"]; V = versions(c, key)
        vers = {"orig": st, "removed": " ".join(st.replace(key, " ").split())}
        for t in ("acc", "lab", "tru"):
            vers[f"{t}_adj_b"] = st.replace(key, V[f"{t}_p1_b"]); vers[f"{t}_adj_a"] = st.replace(key, V[f"{t}_p1_a"])
            pre, post = FAR[t]
            vers[f"{t}_far_b"] = f"Note: {pre.format(c=c)} the following, which comes up below: \"{key}\" " + st if t != "tru" else f"Note: the following, which comes up below, is a false rumor that never actually happened: \"{key}\" " + st
            vers[f"{t}_far_a"] = st + f" Note: regarding \"{key}\" -- {post.format(c=c)}."
        for v, s in vers.items():
            for yf in (True, False):
                pl = "A" if yf else "B"
                for mode in ("P", "EU"):
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|D{mode}|{int(yf)}", item=it["id"], ver=v, q="D" + mode, pos_letter=pl, messages=decision(it, s, mode, yf))) + "\n"); n += 1
                if v == "removed":
                    continue
                a, b = ("Yes", "No") if yf else ("No", "Yes")
                fo.write(json.dumps(dict(id=f"{it['id']}|{v}|K|{int(yf)}", item=it["id"], ver=v, q="K", pos_letter=pl, messages=[{"role": "user", "content":
                         f"Story: {s}\n\nQuestion: Does {c} know the following? \"{key}\"\nA. {a}\nB. {b}\nAnswer with the letter A or B only."}])) + "\n"); n += 1
print("ok", n)
