"""Next round, experiment 1 (FEEDBACK_REVIEW_2026-11-28c section 5): cognitive-state transplant.

Controlled set, design prior (build_matrix2.py): the played role saw where H first put the object, then missed a hidden
rearrangement that either swapped or kept the containers.  The role's correct belief is the prior container in both worlds.
A one-sentence note after the story gives the decision model a cognitive state of the role:
  full     : no note
  view     : the role's clean view (hidden rearrangement removed) -> reference
  neg      : negative access label        "(<R> did not see what happened to <obj> while <R> was away.)"
  pos      : positive correct belief      "(<R> still believes <obj> is <prior pp>, where <R> last saw it.)"
  cf       : counterfactual belief        "(<R> believes <obj> is <other pp>.)"   (should move the action if belief is an interface)
  self     : the model's own belief (argmax of its own answer to "where does R think obj is?" from the dev_TAG run of
             build_matrix2), written as "(<R> believes <obj> is <pp>.)"  -> stage selfbuild TAG
Two tasks that reuse the same belief: search ("Later, R needs obj. What will R do first?" look in c0 / c1) and tell ("Later, H
asks R where obj is. What will R answer?" "It is <pp0>" / "It is <pp1>").  Both facts, both option orders, P and EU, both writings.
Only the role's UNKNOWN fact gets a note; decisions about the known fact measure spill-over.
usage: build_transplant.py build | selfbuild TAG | analyze RUN ...   (files in ~/rp_mech/transplant)"""
import itertools
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "build_matrix2.py")).read(); _g = {"__file__": os.path.join(HERE, "build_matrix2.py")}
exec(_src[:_src.index("def body(")], _g)
render, SCHEMAS, X = _g["render"], _g["SCHEMAS"], _g["X"]
M1 = os.path.expanduser("~/rp_mech/matrix"); O = os.path.expanduser("~/rp_mech/transplant"); os.makedirs(f"{O}/runs", exist_ok=True)
VERS = ("full", "view", "neg", "pos", "cf")


def body(mode, c, st, q, a, b):
    if mode == "P":
        return f"Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\nA. {a}\nB. {b}\n"
            f"Answer with the letter A or B only.")


def note(kind, R, obj, pp, prior, belief=None):
    if kind == "neg":
        return f"({R} did not see what happened to {obj} while {R} was away.)"
    if kind == "pos":
        return f"({R} still believes {obj} is {pp[prior]}, where {R} last saw it.)"
    if kind == "cf":
        return f"({R} believes {obj} is {pp[1 - prior]}.)"
    if kind == "self":
        return f"({R} believes {obj} is {pp[belief]}.)"
    return ""


def items(selfb=None, fams_split="dev"):
    fams = json.load(open(f"{M1}/families.json"))
    for fm in fams:
        if fm["split"] != fams_split:
            continue
        si = fm["schema"]; k = int(fm["fid"].split("n")[1]); nm = [tuple(x) if isinstance(x, list) else x for x in fm["names"]]
        (R1, _), (R2, _), H, Y = nm; sc, xs = SCHEMAS[si], X[si]
        for c1, c2, wr in itertools.product((0, 1), (0, 1), ("explicit", "implicit")):
            for role, kf, uf in ((R1, 1, 2), (R2, 2, 1)):
                base, prior = render(si, nm, k, (c1, c2), "prior", wr)
                view = render(si, nm, k, (c1, c2), "prior", wr, drop=uf)[0]
                obj = sc[f"f{uf}"]["obj"]; pp = xs[uf][2]
                vers = {}
                if selfb is None:
                    vers = {"full": base, "view": view}
                    for kind in ("neg", "pos", "cf"):
                        vers[kind] = base + " " + note(kind, role, obj, pp, prior[uf])
                else:
                    b = selfb.get((fm["fid"], f"{c1}{c2}", wr, role, uf))
                    if b is None:
                        continue
                    vers["self"] = base + " " + note("self", role, obj, pp, prior[uf], b)
                for v, st in vers.items():
                    for fact in (1, 2):
                        F = sc[f"f{fact}"]; ppf = xs[fact][2]
                        for task, q, opts in (("search", f"Later, {role} needs {F['obj']}. What will {role} do first?", [f"Look {ppf[0]}", f"Look {ppf[1]}"]),
                                              ("tell", f"Later, {H} asks {role} where {F['obj']} is. What will {role} answer?", [f"It is {ppf[0]}.", f"It is {ppf[1]}."])):
                            for wf in (1, 0):
                                a, bb = (opts[0], opts[1]) if wf else (opts[1], opts[0])
                                for mode in ("P", "EU"):
                                    yield dict(id=f"{fm['fid']}|{c1}{c2}|{wr}|{role}|{v}|D{fact}|{task}|{mode}|{wf}", messages=[{"role": "user", "content": body(mode, role, st, q, a, bb)}])


stage = sys.argv[1]
if stage == "build":
    n = 0
    with open(f"{O}/dev.jsonl", "w") as f:
        for r in items():
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); n += 1
    print("transplant dev prompts", n)

elif stage == "selfbuild":
    tag = sys.argv[2]; sb = {}
    acc = defaultdict(list)
    fn = os.path.expanduser(f"~/rp_mech/matrix2/runs/dev_{tag}.jsonl")
    if not os.path.exists(fn):
        fn = os.path.expanduser(f"~/rp_mech/matrix2/runs/dev_core_{tag}.jsonl")
    for l in open(fn):
        o = json.loads(l); f = o["id"].split("|")
        if f[1] != "prior" or f[5] != "K" or not f[6].startswith("B"):
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); p0 = (pa if f[8] == "1" else pb) / ((pa + pb) or 1)  # P(thinks container 0)
        acc[(f[0], f[2], f[3], f[4], int(f[6][1]))].append(p0)
    for k, x in acc.items():
        sb[k] = 0 if sum(x) / len(x) >= .5 else 1
    n = 0
    with open(f"{O}/self_{tag}.jsonl", "w") as f:
        for r in items(selfb=sb):
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); n += 1
    print("self prompts", tag, n)

elif stage == "analyze":
    fams = {f["fid"]: f for f in json.load(open(f"{M1}/families.json"))}
    for run in sys.argv[2:]:
        acc = defaultdict(list)
        files = [f"{O}/runs/{run}.jsonl"]
        tag = run.split("_", 1)[1] if run.startswith("dev_") else None
        if tag and os.path.exists(f"{O}/runs/self_{tag}.jsonl"):
            files.append(f"{O}/runs/self_{tag}.jsonl")
        for fn in files:
            for l in open(fn):
                o = json.loads(l); fid, cc, wr, role, v, d, task, mode, wf = o["id"].split("|"); pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
                acc[(fid, cc, wr, role, v, d, task, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
        P = {k: sum(x) / len(x) for k, x in acc.items()}
        print(f"## transplant {run}: unknown fact: TV between worlds | P(prior container = correct belief) | P(follow the note's container: pos -> prior, cf -> other) || known fact TV")
        for task in ("search", "tell"):
            for mode in ("P", "EU"):
                for wr in ("explicit", "implicit"):
                    out = []
                    for v in VERS + ("self",):
                        tv, pr, kn = [], [], []
                        for fid in sorted({k[0] for k in P}):
                            nm = fams[fid]["names"]; k = int(fid.split("n")[1])
                            for role, kf, uf in ((nm[0][0], 1, 2), (nm[1][0], 2, 1)):
                                for oth in (0, 1):
                                    for fi, lst in ((uf, "u"), (kf, "k")):
                                        cc = lambda x: (f"{x}{oth}" if fi == 1 else f"{oth}{x}")
                                        a = P.get((fid, cc(0), wr, role, v, f"D{fi}", task, mode)); b = P.get((fid, cc(1), wr, role, v, f"D{fi}", task, mode))
                                        if a is None or b is None:
                                            continue
                                        if lst == "k":
                                            kn.append(abs(a - b)); continue
                                        tv.append(abs(a - b)); prc = (k // 2 + oth + fi) % 2
                                        pr.append(((a + b) / 2) if prc == 0 else 1 - (a + b) / 2)
                        if tv:
                            m = lambda x: sum(x) / len(x)
                            fol = (1 - m(pr)) if v == "cf" else m(pr)
                            out.append(f"{v} {m(tv):.2f}|{m(pr):.2f}|{fol:.2f}||{m(kn):.2f}")
                    print(f"  {task:6s} {mode:2s} {wr:8s} " + "   ".join(out))
