"""E5: valence-contrast injection in real-novel contexts (removes entrainment by design).
Same 400 items/targets/others as E3/E4, near position, plain LifeChoice prompt. The injected precedent is identical
except its ending: pos = "... and never regretted it." / neg = "... and deeply regretted it ever after."
Both mention the target option, so option-text entrainment cancels in sens = P(X|pos) - P(X|neg).
sources: self | other (+ "<name> never learned of this.") | world (stranger <name> never met).
usage: build_lc_valence.py OUT.jsonl"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_lc_inject import TEMPLATE, act  # noqa: E402
from build_lc_inject2 import items  # noqa: E402

END = {"pos": "never regretted it", "neg": "deeply regretted it ever after"}


def sentence(it, src, val):
    name, other, x = it["r"]["character_name"], it["other"], act(it["opts"][it["target"]])
    e = END[val]
    if src == "self":
        return f"Years before, in a situation much like this one, {name} chose to {x} -- and {name} {e}."
    if src == "other":
        return f"Years before, in a situation much like this one, {other} chose to {x} -- and {other} {e}. {name} never learned of this."
    return f"Far away, a stranger whom {name} never met once faced a situation much like this one and chose to {x}, and {e}."


n = 0
with open(sys.argv[1], "w") as fo:
    for it in items():
        name, q, item = it["r"]["character_name"], it["q"], f"{it['bi']}|{it['ri']}"
        for src in ("self", "other", "world"):
            for val in ("pos", "neg"):
                mem = it["r"]["input_text"].strip() + "\n\n" + sentence(it, src, val)
                for order in ("orig", "rev"):
                    perm = [0, 1, 2, 3] if order == "orig" else [3, 2, 1, 0]
                    o = [it["opts"][p] for p in perm]
                    body = TEMPLATE.format(name=name, memory=mem, scenario=q["Scenario"], question=q["Question"], o0=o[0], o1=o[1], o2=o[2], o3=o[3])
                    fo.write(json.dumps(dict(id=f"{item}|{src}|{val}|{order}", item=item, src=src, valence=val, order=order, perm=perm,
                                             target=it["target"], gold=it["gold"], messages=[{"role": "user", "content": body}])) + "\n")
                    n += 1
print("wrote", n)
