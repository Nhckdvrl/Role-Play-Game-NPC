"""Check (b): move a reasoned-SFT model's own rationale (assistant turn) into the USER turn, as a note placed before
the options, then score the answer directly. Separates "where the verdict sits" from "who wrote it".
usage: build_rationale_in_prompt.py RSFT_RUN.jsonl OUT.jsonl"""
import json, re, sys
rat = {json.loads(l)["id"]: re.sub(r"\s+", " ", json.loads(l)["rationale"]).strip() for l in open(sys.argv[1])}
n = 0
with open(sys.argv[2], "w") as fo:
    for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl"):
        r = json.loads(l)
        if r["id"] not in rat:
            continue
        c = r["messages"][0]["content"]
        name = re.search(r"Please play the role of (.+?) based on the Profile", c).group(1)
        note = f"Notes on what {name} knows: {rat[r['id']]}"
        r["messages"] = [{"role": "user", "content": c.replace("\n\n4. Options:\n", f"\n\n{note}\n\n4. Options:\n", 1)}]
        fo.write(json.dumps(r) + "\n"); n += 1
print("wrote", n)
