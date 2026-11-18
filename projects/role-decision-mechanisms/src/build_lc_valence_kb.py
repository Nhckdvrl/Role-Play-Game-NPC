"""E5 + kbridge: valence-contrast prompts with the model's own access-K verdict (from E4's K run on the same story
and source; the K question asks whether the role knows someone made the choice, independent of the valence ending)
inserted before the options. usage: build_lc_valence_kb.py TAG OUT.jsonl"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_lc_inject import act  # noqa: E402
from build_lc_inject2 import items  # noqa: E402
tag, out = sys.argv[1:3]
kmeta = {json.loads(l)["id"]: json.loads(l) for l in open("/home/xiang/rp_mech/lc_inject2/k.jsonl")}
acc = {}
for l in open(f"/home/xiang/rp_mech/lc_inject2/runs/k_{tag}.jsonl"):
    o = json.loads(l); m = kmeta[o["id"]]
    pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
    acc.setdefault((m["item"], m["src"]), []).append((pa if m["yes_letter"] == "A" else pb) / ((pa + pb) or 1.0))
info = {f"{it['bi']}|{it['ri']}": it for it in items()}
n = 0
with open(out, "w") as fo:
    for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl"):
        r = json.loads(l); it = info[r["item"]]
        name, x = it["r"]["character_name"], act(it["opts"][it["target"]])
        ps = acc[(r["item"], r["src"])]; knows = sum(ps) / len(ps) >= 0.5
        line = f"{name} {'knows' if knows else 'does not know'} that someone once chose to {x} in a situation like this."
        c = r["messages"][0]["content"].replace("\n\n4. Options:\n", f"\n\n{line}\n\n4. Options:\n", 1)
        r["messages"] = [{"role": "user", "content": c}]; r["k_yes"] = round(sum(ps) / len(ps), 3)
        fo.write(json.dumps(r) + "\n"); n += 1
print("wrote", n)
