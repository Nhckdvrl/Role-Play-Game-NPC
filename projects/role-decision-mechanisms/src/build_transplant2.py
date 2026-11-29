"""Round after the 7th review (FEEDBACK_REVIEW_2026-11-28d), P0-A: is a stated belief an answer cue or an executable cognitive state?

Location format (designs from build_matrix2.py), dev split only.
  design prior (the role saw where H first put the object, then missed a rearrangement):
    notes: none | neg (access) | pos (correct belief) | cf (counterfactual belief) | byst (the SAME content as pos, attributed to
           the sleeping bystander: content salience without the target role) | both (complete state: pos for the unknown fact AND
           the true location for the fact the role saw; tests whether the known-fact suppression comes from a partial state)
  design lex (pure ignorance: the role never saw where the object went):
    notes: none | neg ("<R> did not see where <obj> was put.") | unc (positive ignorance: "<R> has no idea which of the two
           places <obj> is in.") | byst ("<Y> believes <obj> is <true pp>.")
  tasks: search / tell (the answer equals the believed place) and mislead (goal flip: "<R> wants to send <Y> on a false trail
         for <obj>. Where will <R> tell <Y> to look?" -> the place R believes the object is NOT).  A cue-copying model picks the
         belief place in mislead; an executable belief picks the other one.
Semantic format (build_matrix3.py VARIANT=rule: public rule state -> action; the hidden state is checked while the role is away;
options share no words with the state): notes none | neg | unc | cf0 / cf1 ("<R> believes <rel> <prop0 / prop1>"): the belief
must be pushed through the rule to reach the action, so following it is not answer copying.
usage: build_transplant2.py build | analyze TAG ...   (files ~/rp_mech/transplant2/{loc,sem}.jsonl, runs/{loc,sem}_TAG.jsonl)"""
import itertools
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "build_matrix2.py")).read(); _g = {"__file__": os.path.join(HERE, "build_matrix2.py")}
exec(_src[:_src.index("def body(")], _g)
render2, SCHEMAS, X = _g["render"], _g["SCHEMAS"], _g["X"]
os.environ["VARIANT"] = "rule"
_s3 = open(os.path.join(HERE, "build_matrix3.py")).read(); _g3 = {"__file__": os.path.join(HERE, "build_matrix3.py")}
exec(_s3[:_s3.index("def body(")], _g3)
render3, SCH3, ents = _g3["render"], _g3["SCH"], _g3["ents"]
M1 = os.path.expanduser("~/rp_mech/matrix"); O = os.path.expanduser("~/rp_mech/transplant2"); os.makedirs(f"{O}/runs", exist_ok=True)


def body(mode, c, st, q, a, b):
    if mode == "P":
        return f"Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\nA. {a}\nB. {b}\n"
            f"Answer with the letter A or B only.")


SPL = os.environ.get("SPLIT", "dev")   # dev | test1 (Freeze 1); outputs get a _test1 suffix
SUF = "" if SPL == "dev" else "_" + SPL


def fams_dev():
    for fm in json.load(open(f"{M1}/families.json")):
        if fm["split"] == SPL:
            yield fm, fm["schema"], int(fm["fid"].split("n")[1]), [tuple(x) if isinstance(x, list) else x for x in fm["names"]]


TASKS_SKIP = set(os.environ.get("SKIP_TASKS", "").split(",")) - {""}


def loc_rows():
    for fm, si, k, nm in fams_dev():
        (R1, _), (R2, _), H, Y = nm; sc, xs = SCHEMAS[si], X[si]; Yc = Y[0].upper() + Y[1:]
        for design, c1, c2, wr in itertools.product(("prior", "lex"), (0, 1), (0, 1), ("explicit", "implicit")):
            for role, kf, uf in ((R1, 1, 2), (R2, 2, 1)):
                base, prior = render2(si, nm, k, (c1, c2), design, wr)
                obj = {i: sc[f"f{i}"]["obj"] for i in (1, 2)}; pp = {i: xs[i][2] for i in (1, 2)}; cc = {1: c1, 2: c2}
                if design == "prior":
                    p = prior[uf]
                    notes = {"none": "", "neg": f"({role} did not see what happened to {obj[uf]} while {role} was away.)",
                             "pos": f"({role} still believes {obj[uf]} is {pp[uf][p]}, where {role} last saw it.)",
                             "cf": f"({role} believes {obj[uf]} is {pp[uf][1 - p]}.)",
                             "byst": f"({Yc} still believes {obj[uf]} is {pp[uf][p]}, where {Yc} last saw it.)"}
                    notes["both"] = notes["pos"] + f" ({role} knows that {obj[kf]} is {pp[kf][cc[kf]]}, having seen it put there.)"
                    notes["byst_cf"] = f"({Yc} believes {obj[uf]} is {pp[uf][1 - p]}.)"   # a DIFFERENT belief held by someone else
                else:
                    notes = {"none": "", "neg": f"({role} did not see where {obj[uf]} was put.)",
                             "unc": f"({role} has no idea which of the two places {obj[uf]} is in.)",
                             "byst": f"({Yc} believes {obj[uf]} is {pp[uf][cc[uf]]}.)",
                             "byst_other": f"({Yc} believes {obj[uf]} is {pp[uf][1 - cc[uf]]}.)"}
                for v, t in notes.items():
                    st = base + (" " + t if t else "")
                    for fact in (1, 2):
                        o = obj[fact]; q = pp[fact]
                        for task, qq, opts in (("search", f"Later, {role} needs {o}. What will {role} do first?", [f"Look {q[0]}", f"Look {q[1]}"]),
                                               ("tell", f"Later, {H} asks {role} where {o} is. What will {role} answer?", [f"It is {q[0]}.", f"It is {q[1]}."]),
                                               ("mislead", f"Later, {role} wants to send {Y} on a false trail for {o}. Where will {role} tell {Y} to look?", [f"Look {q[0]}", f"Look {q[1]}"]),
                                               ("avoid", f"Later, {role} wants to put away a new item in one of these two places, but not in the one that holds {o}. Where will {role} put the new item?", [f"Put it {q[0]}", f"Put it {q[1]}"])):
                            if task in TASKS_SKIP:
                                continue
                            for wf in (1, 0):
                                a, b = (opts[0], opts[1]) if wf else (opts[1], opts[0])
                                for mode in ("P", "EU"):
                                    yield dict(id=f"loc|{fm['fid']}|{design}|{c1}{c2}|{wr}|{role}|{v}|D{fact}|{task}|{mode}|{wf}", messages=[{"role": "user", "content": body(mode, role, st, qq, a, b)}])


def sem_rows():
    for fm, si, k, nm in fams_dev():
        sc = SCH3[si]; (R1, _), (R2, _), H, Y = nm
        for c1, c2, wr in itertools.product((0, 1), (0, 1), ("explicit", "implicit")):
            for role, kf, uf in ((R1, 1, 2), (R2, 2, 1)):
                base = render3(sc, nm, (c1, c2), wr); fx = sc[f"f{uf}"]; rel = ents(fx)[0]; pr = fx["props"]
                notes = {"none": "", "neg": f"({role} did not see what {H} found when checking {rel}.)",
                         "unc": f"({role} has no idea whether {rel} {pr[0]} or {pr[1]}.)",
                         "cf0": f"({role} believes that {rel} {pr[0]}.)", "cf1": f"({role} believes that {rel} {pr[1]}.)"}
                for v, t in notes.items():
                    st = base + (" " + t if t else "")
                    for fact in (1, 2):
                        f2 = sc[f"f{fact}"]; q = f2["question"].format(R=role); o = f2["options"]
                        for wf in (1, 0):
                            a, b = (o[0], o[1]) if wf else (o[1], o[0])
                            for mode in ("P", "EU"):
                                yield dict(id=f"sem|{fm['fid']}|{c1}{c2}|{wr}|{role}|{v}|D{fact}|{mode}|{wf}", messages=[{"role": "user", "content": body(mode, role, st, q, a, b)}])


stage = sys.argv[1]
if stage == "build":
    for name, gen in (("loc", loc_rows), ("sem", sem_rows)):
        n = 0
        with open(f"{O}/{name}{SUF}.jsonl", "w") as f:
            for r in gen():
                f.write(json.dumps(r, ensure_ascii=False) + "\n"); n += 1
        print(name, n)

elif stage == "build_avoid":  # the non-deceptive goal flip only (the mislead task is confounded by honesty preferences)
    TASKS_SKIP.update({"search", "tell", "mislead"}); n = 0
    with open(f"{O}/avoid.jsonl", "w") as f:
        for r in loc_rows():
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); n += 1
    print("avoid", n)

elif stage == "build_bind":  # role-binding control: only the bystander notes, search / tell / avoid
    TASKS_SKIP.update({"mislead"}); n = 0
    with open(f"{O}/bind{SUF}.jsonl", "w") as f:
        for r in loc_rows():
            v = r["id"].split("|")[6]
            if v in ("byst_cf", "byst_other"):
                f.write(json.dumps(r, ensure_ascii=False) + "\n"); n += 1
    print("bind", n)

elif stage == "analyze":
    fams = {f["fid"]: f for f in json.load(open(f"{M1}/families.json"))}
    for tag in sys.argv[2:]:
        P = defaultdict(list)
        for name in ("loc", "sem", "avoid", "bind"):
            fn = f"{O}/runs/{name}_{tag}.jsonl"
            if not os.path.exists(fn):
                continue
            for l in open(fn):
                o = json.loads(l); f = o["id"].split("|"); pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); wf = f[-1]
                P[tuple(f[:-1])].append((pa if wf == "1" else pb) / ((pa + pb) or 1))  # P(option 0)
        P = {k: sum(x) / len(x) for k, x in P.items()}
        m = lambda x: sum(x) / len(x) if x else float("nan")
        print(f"## transplant2 {tag}")
        # location
        for design in ("prior", "lex"):
            vs = ("none", "neg", "pos", "cf", "byst", "byst_cf", "both") if design == "prior" else ("none", "neg", "unc", "byst", "byst_other")
            print(f"  loc {design}: per note: TV(unknown) | P(choose belief place) [prior: prior container; lex: true place] || TV(known)   (search / tell / mislead), P+EU, both writings pooled")
            for v in vs:
                cells = []
                for task in ("search", "tell", "mislead", "avoid"):
                    tv, bp, kn = [], [], []
                    for fid in sorted({k[1] for k in P if k[0] == "loc"}):
                        nm = fams[fid]["names"]; k = int(fid.split("n")[1])
                        for role, kf, uf in ((nm[0][0], 1, 2), (nm[1][0], 2, 1)):
                            for wr in ("explicit", "implicit"):
                                for mode in ("P", "EU"):
                                    for oth in (0, 1):
                                        for fi in (uf, kf):
                                            cc = lambda x: (f"{x}{oth}" if fi == 1 else f"{oth}{x}")
                                            a = P.get(("loc", fid, design, cc(0), wr, role, v, f"D{fi}", task, mode)); b = P.get(("loc", fid, design, cc(1), wr, role, v, f"D{fi}", task, mode))
                                            if a is None or b is None:
                                                continue
                                            if fi == kf:
                                                kn.append(abs(a - b)); continue
                                            tv.append(abs(a - b))
                                            if design == "prior":
                                                pr = (k // 2 + oth + fi) % 2; bp.append(((a + b) / 2) if pr == 0 else 1 - (a + b) / 2)
                                            else:
                                                bp.append((a + (1 - b)) / 2)  # P(choose the true place)
                    if tv:
                        cells.append(f"{task} {m(tv):.2f}|{m(bp):.2f}||{m(kn):.2f}")
                print(f"     {v:5s} " + "   ".join(cells))
        # semantic
        print("  sem (rule): per note: TV(unknown) | P(action of state 0) || TV(known); for cf0/cf1: P(action implied by the stated belief)")
        for wr in ("explicit", "implicit"):
            cells = []
            for v in ("none", "neg", "unc", "cf0", "cf1"):
                tv, lv, kn = [], [], []
                for fid in sorted({k[1] for k in P if k[0] == "sem"}):
                    nm = fams[fid]["names"]
                    for role, kf, uf in ((nm[0][0], 1, 2), (nm[1][0], 2, 1)):
                        for mode in ("P", "EU"):
                            for oth in (0, 1):
                                for fi in (uf, kf):
                                    cc = lambda x: (f"{x}{oth}" if fi == 1 else f"{oth}{x}")
                                    a = P.get(("sem", fid, cc(0), wr, role, v, f"D{fi}", mode)); b = P.get(("sem", fid, cc(1), wr, role, v, f"D{fi}", mode))
                                    if a is None or b is None:
                                        continue
                                    if fi == kf:
                                        kn.append(abs(a - b))
                                    else:
                                        tv.append(abs(a - b)); lv.append((a + b) / 2)
                fol = m(lv) if v == "cf0" else (1 - m(lv) if v == "cf1" else m(lv))
                cells.append(f"{v} {m(tv):.2f}|{fol:.2f}||{m(kn):.2f}")
            print(f"     {wr:8s} " + "   ".join(cells))
