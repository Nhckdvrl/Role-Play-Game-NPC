"""Split the E5 valence sensitivity of a think-format run by whether the generated trace states that the role does not
know (access language). Pairs pos/neg of the same item, src, order; a pair counts as 'labelled' if either trace has it.
usage: analyze_think_labels.py RUN.jsonl [PROMPTS=think.jsonl]"""
import json, math, re, sys
from collections import defaultdict
V = "/home/xiang/rp_mech/lc_valence"
P = {json.loads(l)["id"]: json.loads(l) for l in open(sys.argv[2] if len(sys.argv) > 2 else f"{V}/think.jsonl")}
ACC = re.compile(r"(does not|doesn't|did not|didn't|cannot|can't|could not|couldn't|has no way|would not|wouldn't|is not|isn't) "
                 r"(know|be aware|have known|have heard|aware)|unaware|never (heard|learned|knew|found out)|no knowledge|not know", re.I)
d = defaultdict(dict)
for l in open(sys.argv[1]):
    o = json.loads(l); m = P[o["id"]]
    lp = [o["lp" + x] for x in "ABCD"][:len(m["perm"])]
    ps = [math.exp(x) for x in lp]; s = sum(ps) or 1.0
    p = ps[m["perm"].index(m["target"])] / s
    rat = re.sub(r'"[^"]*"|“[^”]*”', " ", o.get("rationale", ""))  # quoted copies of prompt lines are not the model's own statement
    c = m["messages"][-1]["content"]
    who = re.search(r"situation much like this one, (.+?) chose", c)
    keys = ["regret", "stranger", "years before", "far away"] + ([who.group(1).split(" (")[0].lower()] if who else [])
    ment = any(k in rat.lower() for k in keys)
    keys2 = keys + ["precedent", "similar situation", "this one", "learned of this", "that choice", "that decision"]
    sents = re.split(r"(?<=[.!?])\s+|\n+", rat)
    acc_p = any(ACC.search(x) and any(k in x.lower() for k in keys2) for x in sents)  # access statement ABOUT the precedent
    lab = "access" if acc_p else ("mention" if ment else "none")
    d[(m["item"], m["src"], m["order"])][m["valence"]] = (p, lab)
for src in ("self", "other", "world"):
    g = defaultdict(list)
    for (it, s, od), v in d.items():
        if s != src or len(v) < 2:
            continue
        ls = {v["pos"][1], v["neg"][1]}
        lab = "access" if "access" in ls else ("mention" if "mention" in ls else "none")
        g[lab].append(v["pos"][0] - v["neg"][0]); g["all"].append(v["pos"][0] - v["neg"][0])
    print(src, " | ".join(f"{k}: n={len(x)} sens={sum(x)/len(x):+.3f}" for k, x in g.items() if x))
