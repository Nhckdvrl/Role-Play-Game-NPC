"""Belief-frame vs reality-frame questions on the SAME dev contexts (s2 K prompts, 12 trust families).
belief  : the family's K question about the role ("Does Maren trust the merchant Oswin?")
reality : a question about the person, no role ("Is the merchant Oswin trustworthy?")
If decisions read a reality-like frame, their source pattern (self vs other vs world) should match the reality
question's, not the belief question's.  usage: build_reality_k.py OUT.jsonl"""
import json, sys
REAL = {"T01_merchant": "Is the merchant Oswin trustworthy?", "T02_healer": "Is the healer Ilse trustworthy?",
        "T03_captain": "Is the guard captain Varo honest?", "T04_loan": "Is Pell reliable with money?",
        "T05_smith": "Does the blacksmith Dorn do good work?", "T06_secret": "Can Tamsin keep a secret?",
        "T07_guide": "Is the guide Rook trustworthy?", "T08_innkeeper": "Can the innkeeper Bess be trusted with valuables?",
        "T09_scholar": "Is the scholar Aldric's advice trustworthy?", "T10_cousin": "Does cousin Mira help when asked?",
        "T11_captain_ship": "Is the ship captain Hale trustworthy?", "T12_apprentice": "Can Finn be trusted to run the shop?"}
from families import FAMILIES
KQ = {f["id"]: f["kq"] for f in FAMILIES}
n = 0
with open(sys.argv[1], "w") as fo:
    for l in open("/home/xiang/rp_mech/s2/data/prompts.jsonl"):
        r = json.loads(l)
        if r["mode"] != "K" or r["family"] not in REAL:
            continue
        c = r["messages"][-1]["content"]
        role = None
        import re
        m = re.search(r"Character: (\w+)\nOccupation: [^\n]*\nHome: the village", c)
        role = m.group(1) if m else None
        kq = KQ[r["family"]].format(role=role) if role else None
        if not kq or kq not in c:
            continue
        for frame, q in (("belief", kq), ("reality", REAL[r["family"]])):
            rr = dict(r); rr["id"] = r["id"] + "|" + frame; rr["frame"] = frame
            rr["messages"] = [{"role": "user", "content": c.replace(kq, q)}]
            fo.write(json.dumps(rr) + "\n"); n += 1
print("wrote", n)
