"""E5c: conclusion-bridge vs access-fact bridge on the E5 valence contrast (hypothesis from [ec5ee2]: decisions read
role-frame CONCLUSIONS but do not execute filtering, so a written access FACT (kbridge) barely helps while a
written belief-frame conclusion should).
stage k   : belief-frame conclusion question on each E5 story (both valences, all sources), both option orders:
            "Based only on what <name> knows, would <name> see choosing to <X> as a good idea?  A. Yes  B. No"
stage post: E5 prompts with the model's own conclusion inserted before the options:
            "Based only on what <name> knows, <name> would [not] see choosing to <X> as a good idea."
Both the question and the bridge mention X identically in the pos and neg variants, so entrainment cancels in sens.
usage: build_lc_concl.py k OUT_DIR
       build_lc_concl.py post OUT_DIR K_RUN TAG"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_lc_inject import act  # noqa: E402
from build_lc_inject2 import items  # noqa: E402

stage, out = sys.argv[1], sys.argv[2]
info = {f"{it['bi']}|{it['ri']}": it for it in items()}
E5 = [json.loads(l) for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl")]
if stage == "k":
    with open(f"{out}/concl_k.jsonl", "w") as fo:
        seen = set()
        for r in E5:
            key = (r["item"], r["src"], r["valence"])
            if key in seen:
                continue
            seen.add(key)
            it = info[r["item"]]; name, x = it["r"]["character_name"], act(it["opts"][it["target"]])
            c = r["messages"][0]["content"]
            mem = c[c.index("1.2. Memory\n") + len("1.2. Memory\n"):c.index("\n\n2. Scenario:")]
            scen = c[c.index("2. Scenario:\n") + len("2. Scenario:\n"):c.index("\n\n3. Question:")]
            for yes_first in (True, False):
                a, b = ("Yes", "No") if yes_first else ("No", "Yes")
                body = (f"Below is the Memory of the character {name}: specific events {name} has experienced or knows about.\n\n# Memory\n{mem}\n\n"
                        f"# Scenario\n{scen}\n\nQuestion: Based only on what {name} knows, would {name} see choosing to {x} as a good idea?\n"
                        f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
                fo.write(json.dumps(dict(id=f"{r['item']}|{r['src']}|{r['valence']}|{int(yes_first)}", item=r["item"], src=r["src"], valence=r["valence"],
                                         yes_letter="A" if yes_first else "B", messages=[{"role": "user", "content": body}])) + "\n")
    print("ok k")
else:
    krun, tag = sys.argv[3], sys.argv[4]
    meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{out}/concl_k.jsonl")}
    acc = {}
    for l in open(krun):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc.setdefault((m["item"], m["src"], m["valence"]), []).append((pa if m["yes_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    with open(f"{out}/concl_{tag}.jsonl", "w") as fo:
        for r in E5:
            it = info[r["item"]]; name, x = it["r"]["character_name"], act(it["opts"][it["target"]])
            ps = acc[(r["item"], r["src"], r["valence"])]; good = sum(ps) / len(ps) >= 0.5
            line = f"Based only on what {name} knows, {name} would {'' if good else 'not '}see choosing to {x} as a good idea."
            c = r["messages"][0]["content"].replace("\n\n4. Options:\n", f"\n\n{line}\n\n4. Options:\n", 1)
            r2 = dict(r); r2["messages"] = [{"role": "user", "content": c}]; r2["k_good"] = round(sum(ps) / len(ps), 3)
            fo.write(json.dumps(r2) + "\n")
    print("ok post", tag)
