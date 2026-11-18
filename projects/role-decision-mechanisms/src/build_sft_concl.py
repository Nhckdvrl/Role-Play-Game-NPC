"""Conclusion-style reasoned targets (cSFT). E5c showed decisions adopt a written role-frame CONCLUSION but only
partly execute a written ACCESS FACT; dSFT's rationale states access facts and leaves a residual leak even when
correct. Here the target adds, after the access rationale of the decorrelated data (build_sft_decorr.py), a
role-frame conclusion about the options, then the answer:
  role holds the attitude : "So, based only on what <role> knows, <role> would favour "<option of the answer>"."
  role holds nothing      : "So nothing <role> knows favours either option; <role> would decide on practical grounds."
usage: build_sft_concl.py DECORR_DATA.jsonl OUT.jsonl"""
import json, re, sys

n = 0
with open(sys.argv[2], "w") as fo:
    for l in open(sys.argv[1]):
        r = json.loads(l)
        user = r["messages"][-2]["content"]; tgt = r["messages"][-1]["content"]
        role = re.search(r"(?:You are|Play the character|What will|Which option is) (\w+)", user).group(1)
        letter = re.findall(r"Answer:\s*([AB])", tgt)[-1]
        opt = re.search(rf"^{letter}\. (.*)$", user, flags=re.M).group(1).strip().rstrip(".")
        holds = r["owner"] in ("self", "told") and r["valence"] in ("pos", "neg")
        concl = (f'So, based only on what {role} knows, {role} would favour "{opt}". ' if holds
                 else f"So nothing {role} knows favours either option; {role} would decide on practical grounds. ")
        r["messages"][-1] = {"role": "assistant", "content": tgt.replace(f"Answer: {letter}", concl + f"Answer: {letter}")}
        fo.write(json.dumps(r) + "\n"); n += 1
print("wrote", n)
