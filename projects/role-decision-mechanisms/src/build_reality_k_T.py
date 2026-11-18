"""Belief vs reality frame on the held-out T set (10 trust families, 3 formats, incl. told). Same construction as
build_reality_k.py. usage: build_reality_k_T.py OUT.jsonl"""
import json, sys
from families_test import TFAMILIES
REAL = {"X01_landlord": "Is the landlord Mr. Okafor trustworthy?", "X02_mechanic": "Is the mechanic at Reyes Garage trustworthy?",
        "X04_colleague": "Is colleague Henrik trustworthy?", "X07_engineer": "Is engineer Tanaka trustworthy?",
        "X09_supplier": "Is the cargo trader Delacroix trustworthy?", "X11_medic": "Is the station medic Dr. Ibsen trustworthy?",
        "X13_tutor": "Is the tutor Dr. Weiss trustworthy?", "X14_roommate": "Can roommate Jasper be trusted with belongings?",
        "X16_groupwork": "Is classmate Rosa a trustworthy project partner?", "X18_library": "Is librarian Mrs. Achebe trustworthy?"}
FAM = {f["id"]: f for f in TFAMILIES}
n = 0
with open(sys.argv[1], "w") as fo:
    for l in open("/home/xiang/rp_mech/test/data/prompts.jsonl"):
        r = json.loads(l)
        if r["mode"] != "K" or r["family"] not in REAL:
            continue
        c = r["messages"][-1]["content"]; kq = FAM[r["family"]]["kq"].format(role=FAM[r["family"]]["role"])
        if kq not in c:
            continue
        for frame, q in (("belief", kq), ("reality", REAL[r["family"]])):
            rr = dict(r); rr["id"] = r["id"] + "|" + frame; rr["frame"] = frame
            rr["messages"] = [{"role": "user", "content": c.replace(kq, q)}]
            fo.write(json.dumps(rr) + "\n"); n += 1
print("wrote", n)
