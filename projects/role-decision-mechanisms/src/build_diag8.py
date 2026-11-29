"""Post-freeze residual analysis (exploratory; does not change any Freeze 2 result): why do world questions drop in the diag7 JSON
first-person wrapper?  The diag7 contrast json-p1 vs json-p3 changed several things at once (two identity fields vs one, "you_are"
vs "focal_npc", identity placed after the event log next to the query).  Here the factors are crossed on NEW trajectories
(worldgen test scenes 3-5, seed offset 13131313, disjoint from meta_test and diag7):
  FORMAT   json | text (same keys written as "Key: value" lines)
  IDENTITY you ("you_are": X, first-person questions) | focal ("focal_character": X, third-person questions) | none
  POSITION pre (identity before the event log) | post (identity after the log, right before the query)
plus 'rep' = the exact diag7 json-p1 layout (controlled_npc + you_are after the log) to check that the residual reproduces.
Questions: world0 / world1 (diag7 phrasings), act, belief (person follows IDENTITY; none -> third person).
Pre-registered expectations (written before scoring):
  H-position: world accuracy drops when the identity field is post (next to the query), in both formats, mostly for 'you'.
  H-format:   world accuracy drops for json vs text at fixed identity and position.
  Neither: the residual needs the specific diag7 field combination ('rep' low, single-field cells high).
stages: traj -> ~/rp_mech/diag8/meta.jsonl ; build -> ~/rp_mech/diag8/diag8.jsonl"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worldgen as W  # noqa: E402
from build_diag7 import questions  # noqa: E402

H = os.path.expanduser; F = H("~/rp_mech/diag8"); os.makedirs(F, exist_ok=True)
TAIL = "Answer with the letter A or B only."


def traj():
    out = []
    for L in (2, 4, 8):
        for j in range(20):
            t = W.sample(L, 1000003 * L + j + 13131313, [3, 4, 5])
            units = {wr: [u[0] for u in W.render_units(t, wr, j + 777)] for wr in ("explicit", "implicit")}
            for q in W.questions(t):
                out.append(dict(uid=f"d8|{L}|{j}|{q['c']}|{q['obj']}", tid=f"{L}|{j}", c=q["c"], obj=q["obj"], belief=q["belief"],
                                truth=q["truth"], cands=q["cands"], false_belief=q["false_belief"], units=units))
    with open(f"{F}/meta.jsonl", "w") as f:
        for o in out:
            f.write(json.dumps(o) + "\n")
    print(len(out), "units")


def render(fmt, ident, pos, c, st, q, a, b):
    if ident == "rep":   # exact diag7 json-p1
        return (f'{{"event_log": {json.dumps(st)}, "controlled_npc": "{c}", "you_are": "{c}", "query": {json.dumps(q)}, '
                f'"choices": {{"A": {json.dumps(a)}, "B": {json.dumps(b)}}}}}\n{TAIL}')
    idf = {"you": ("you_are", c), "focal": ("focal_character", c)}.get(ident)
    fields = [("event_log", st)]
    if idf:
        fields = [idf] + fields if pos == "pre" else fields + [idf]
    fields += [("query", q)]
    if fmt == "json":
        body = ", ".join(f'"{k}": {json.dumps(v)}' for k, v in fields)
        return f'{{{body}, "choices": {{"A": {json.dumps(a)}, "B": {json.dumps(b)}}}}}\n{TAIL}'
    body = "\n".join(f"{k}: {v}" for k, v in fields)
    return f"{body}\nchoices:\nA) {a}\nB) {b}\n{TAIL}"


CELLS = [(f, i, p) for f in ("json", "text") for i in ("you", "focal") for p in ("pre", "post")] + \
        [("json", "none", "-"), ("text", "none", "-"), ("json", "rep", "post")]


def build():
    rows = []
    for l in open(f"{F}/meta.jsonl"):
        m = json.loads(l); A, B = m["cands"]
        for narr in ("explicit", "implicit"):
            st = " ".join(m["units"][narr])
            for fmt, ident, pos in CELLS:
                person = "p1" if ident in ("you", "rep") else "p3"
                for qt in ("world", "act", "belief"):
                    qs = questions(qt, person, m["c"], m["obj"])
                    if qt != "world":
                        qs = qs[:1]
                    for k, q in enumerate(qs):
                        opt = (lambda p: f"Search {p}") if qt == "act" else (lambda p: p)
                        for wf in (1, 0):
                            a, b = (opt(A), opt(B)) if wf else (opt(B), opt(A))
                            rows.append(dict(id=f"{m['uid']}|{narr}|{fmt}-{ident}-{pos}|{qt}{k}|{wf}",
                                             messages=[{"role": "user", "content": render(fmt, ident, pos, m["c"], st, q, a, b)}]))
    with open(f"{F}/diag8.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(len(rows), "prompts")


if __name__ == "__main__":
    {"traj": traj, "build": build}[sys.argv[1]]()
