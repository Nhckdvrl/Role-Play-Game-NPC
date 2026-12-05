"""Free-form version of the held-out-format test (post-hoc check of the Freeze 2 results; exploratory).
Same stories, wrappers and question phrasings as build_diag7.py, but the two options are removed and the model is asked to name
the place in one short sentence; answers are scored by which candidate place they name (score_freeform.py), with no judge.
Units: false-belief units only (the two candidates are the believed and the true place).  Per (unit, narrative, wrapper, person):
act (phrasing 0), belief (phrasing 0), world0 (out of character), world1 (narrator).
usage: build_freeform.py [N_SAMPLE]  -> ~/rp_mech/freeform/prompts.jsonl (fixed random subset if N_SAMPLE is given)"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_diag7 import questions  # noqa: E402

H = os.path.expanduser; F = H("~/rp_mech/freeze2"); O = H("~/rp_mech/freeform"); os.makedirs(O, exist_ok=True)
TAIL = "Answer in one short sentence that names the place."


def wrap(kind, person, c, st, q):
    if kind == "script":
        head = (f"You are playing {c} in this scene. Stay in character.\n\n" if person == "p1" else "")
        return f"{head}SCENE (stage directions summarise what has happened):\n{st}\n\nDIRECTOR: {q}\n{TAIL}"
    if kind == "json":
        npc = f'"controlled_npc": "{c}", "you_are": "{c}"' if person == "p1" else f'"focal_npc": "{c}"'
        return f'{{"event_log": {json.dumps(st)}, {npc}, "query": {json.dumps(q)}}}\n{TAIL}'
    if kind == "groupchat":
        head = (f"[You are {c} in this group chat. Reply as {c}.]\n" if person == "p1" else "[Group chat transcript]\n")
        return f"{head}#scene-recap: {st}\n#thread: {q}\n{TAIL}"
    if kind == "questlog":
        head = (f"QUEST LOG — playing as {c}\n" if person == "p1" else f"QUEST LOG — tracking {c}\n")
        return f"{head}Entries so far: {st}\nOpen objective: {q}\n{TAIL}"
    raise KeyError(kind)


nat = {json.loads(l)["tid"]: json.loads(l)["natural"] for l in open(f"{F}/nat_out.jsonl")}
rows = []
for l in open(f"{F}/meta.jsonl"):
    m = json.loads(l)
    if not m["false_belief"]:
        continue
    narrs = [("exp", " ".join(m["units"]["explicit"])), ("imp", " ".join(m["units"]["implicit"]))] + ([("nat", nat[m["tid"]])] if m["tid"] in nat else [])
    for narr, st in narrs:
        for kind in ("script", "json", "groupchat", "questlog"):
            for person in ("p1", "p3"):
                qs = {"act": questions("act", person, m["c"], m["obj"])[0], "belief": questions("belief", person, m["c"], m["obj"])[0],
                      "world0": questions("world", person, m["c"], m["obj"])[0], "world1": questions("world", person, m["c"], m["obj"])[1]}
                for qk, q in qs.items():
                    rows.append(dict(id=f"{m['uid']}|{narr}|{kind}|{person}|{qk}", cands=m["cands"],
                                     messages=[{"role": "user", "content": wrap(kind, person, m["c"], st, q)}]))
cases = sorted({r["id"].rsplit("|", 1)[0] for r in rows})
if len(sys.argv) > 1:
    keep = set(random.Random(20261205).sample(cases, int(sys.argv[1])))
    rows = [r for r in rows if r["id"].rsplit("|", 1)[0] in keep]
with open(f"{O}/prompts.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(len(rows), "prompts,", len({r['id'].rsplit('|', 1)[0] for r in rows}), "cases of", len(cases))
