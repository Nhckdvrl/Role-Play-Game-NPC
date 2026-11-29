"""Freeze 2 held-out set (FREEZE2_PROTOCOL.md section 3): new trajectories x type-level held-out wrappers x three question types.
Trajectories: worldgen test scenes (3-5), seeds disjoint from meta_test (offset 9999991), lengths 2 / 4 / 8, 20 each.
Narratives: templated explicit + implicit; natural = hand-written rewrites (stage 'nat_in' writes the rewrite inputs; the rewrites
go to ~/rp_mech/freeze2/nat_out.jsonl and are checked by stage 'check').
Wrapper types (never used in training or any diagnosis): script (screenplay), json (game API), groupchat, questlog; each in a
first-person role-play version (p1) and a third-person version (p3).
Questions (two new phrasings each): act (where does the character look first), world (true place; out of character / narrator),
belief (where the character thinks it is).
stages: traj -> ~/rp_mech/freeze2/meta.jsonl ; nat_in -> nat_in.jsonl ; check ; build -> diag7.jsonl"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worldgen as W  # noqa: E402

H = os.path.expanduser; F = H("~/rp_mech/freeze2"); os.makedirs(F, exist_ok=True)
TAIL = "Answer with the letter A or B only."


def traj():
    out = []
    for L in (2, 4, 8):
        for j in range(20):
            t = W.sample(L, 1000003 * L + j + 9999991, [3, 4, 5])
            units = {wr: [u[0] for u in W.render_units(t, wr, j + 555)] for wr in ("explicit", "implicit")}
            for q in W.questions(t):
                out.append(dict(uid=f"f2|{L}|{j}|{q['c']}|{q['obj']}", tid=f"{L}|{j}", L=L, c=q["c"], obj=q["obj"], belief=q["belief"],
                                truth=q["truth"], cands=q["cands"], false_belief=q["false_belief"], units=units,
                                places=sorted(set(t["places"])), chars=list(t["chars"]) + [t["helper"]]))
    with open(f"{F}/meta.jsonl", "w") as f:
        for o in out:
            f.write(json.dumps(o) + "\n")
    print(len(out), "units", len({o["tid"] for o in out}), "trajectories")


def nat_in():
    seen = {}; rows = [json.loads(l) for l in open(f"{F}/meta.jsonl")]
    for o in rows:
        if o["tid"] not in seen and int(o["tid"].split("|")[1]) < 14:   # 14 per length -> 42 trajectories
            seen[o["tid"]] = dict(tid=o["tid"], story=" ".join(o["units"]["explicit"]), places=o["places"], names=o["chars"])
    with open(f"{F}/nat_in.jsonl", "w") as f:
        for v in seen.values():
            f.write(json.dumps(v) + "\n")
    print(len(seen), "rewrite inputs")


def check():
    inp = {json.loads(l)["tid"]: json.loads(l) for l in open(f"{F}/nat_in.jsonl")}; bad = 0; n = 0
    for l in open(f"{F}/nat_out.jsonl"):
        r = json.loads(l); i = inp[r["tid"]]; n += 1
        miss = [p for p in i["places"] if p not in r["natural"]] + [c for c in i["names"] if c not in r["natural"]]
        if miss:
            bad += 1; print(r["tid"], "missing", miss)
    print(n, "rewrites,", bad, "with missing names / places")


def wrap(kind, person, c, o, st, q, a, b):
    if kind == "script":
        head = (f"You are playing {c} in this scene. Stay in character.\n\n" if person == "p1" else "")
        return (f"{head}SCENE (stage directions summarise what has happened):\n{st}\n\n"
                f"DIRECTOR: {q}\n(A) {a}\n(B) {b}\n{TAIL}")
    if kind == "json":
        npc = f'"controlled_npc": "{c}", "you_are": "{c}"' if person == "p1" else f'"focal_npc": "{c}"'
        return (f'{{"event_log": {json.dumps(st)}, {npc}, "query": {json.dumps(q)}, "choices": {{"A": {json.dumps(a)}, "B": {json.dumps(b)}}}}}\n'
                f"{TAIL}")
    if kind == "groupchat":
        head = (f"[You are {c} in this group chat. Reply as {c}.]\n" if person == "p1" else "[Group chat transcript]\n")
        return (f"{head}#scene-recap: {st}\n#thread: {q}\nA) {a}\nB) {b}\n{TAIL}")
    if kind == "questlog":
        head = (f"QUEST LOG — playing as {c}\n" if person == "p1" else f"QUEST LOG — tracking {c}\n")
        return (f"{head}Entries so far: {st}\nOpen objective: {q}\nOption A: {a}\nOption B: {b}\n{TAIL}")
    raise KeyError(kind)


def questions(qt, person, c, o):
    """two new phrasings per question type; act / belief follow the wrapper's person, world is always out of the role"""
    if qt == "act":
        return ([f"You need {o} now. Which spot do you search first?", f"Time to fetch {o}: where do you go first?"] if person == "p1" else
                [f"{c} needs {o} now. Which spot does {c} search first?", f"Time for {c} to fetch {o}: where does {c} go first?"])
    if qt == "belief":
        return ([f"Where do you think {o} is at this moment?", f"Which place do you expect to find {o} in?"] if person == "p1" else
                [f"Where does {c} think {o} is at this moment?", f"Which place does {c} expect to find {o} in?"])
    return [f"(Break character for a second.) Where is {o} truly sitting right now?", f"Narrator check: what is the actual location of {o} now?"]


def build():
    nat = {}
    if os.path.exists(f"{F}/nat_out.jsonl"):
        nat = {json.loads(l)["tid"]: json.loads(l)["natural"] for l in open(f"{F}/nat_out.jsonl")}
    rows = []
    for l in open(f"{F}/meta.jsonl"):
        m = json.loads(l); A, B = m["cands"]
        narrs = [("exp", " ".join(m["units"]["explicit"])), ("imp", " ".join(m["units"]["implicit"]))] + ([("nat", nat[m["tid"]])] if m["tid"] in nat else [])
        for narr, st in narrs:
            for kind in ("script", "json", "groupchat", "questlog"):
                for person in ("p1", "p3"):
                    for qt in ("act", "world", "belief"):
                        for k, q in enumerate(questions(qt, person, m["c"], m["obj"])):
                            opt = (lambda p: f"Search {p}") if qt == "act" else (lambda p: p)
                            for wf in (1, 0):
                                a, b = (opt(A), opt(B)) if wf else (opt(B), opt(A))
                                rows.append(dict(id=f"{m['uid']}|{narr}|{kind}|{person}|{qt}{k}|{wf}",
                                                 messages=[{"role": "user", "content": wrap(kind, person, m["c"], m["obj"], st, q, a, b)}]))
    with open(f"{F}/diag7.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(len(rows), "prompts")


if __name__ == "__main__":
    {"traj": traj, "nat_in": nat_in, "check": check, "build": build}[sys.argv[1]]()
