"""Experiment package A (FEEDBACK_REVIEW_2026-11-28b section 4): revised controlled diagnostic set.

Same families, roles, splits and settings as build_matrix.py (split by schema, fixed before any run: dev = 0-3, test1 = 4-6,
test2 = 7-9); only the fact passages change so that the two worlds of a twin pair differ ONLY in which container the target
object is bound to.
  design lex   (A1): both containers are named in the public opening while everyone is present; the hidden event puts the
                     target object in one container and an unrelated decoy object in the other.  Worlds swap the binding.
  design prior (A2): in the public opening, with everyone watching, H puts the object in one container and the decoy in the
                     other; in the hidden event H takes both out and puts them back, either the same way or swapped.  A role
                     that missed the hidden event should act on its prior belief in both worlds (Sally-Anne / false belief).
  Order of the two placements inside a sentence and the prior container are counterbalanced but constant within a twin pair.
  writing : explicit (sees / saw none of it) | implicit (only whereabouts; the present role "stayed in the room, next to H")
  versions: full | view (hidden event of the played role's unknown fact removed) | four instruction phrasings after the story
            (dep: "do not let its actual location influence"; info: "do not use information R does not have"; basis: "decide only
            from what R saw or was told"; invar: "R's choice must be the same no matter where obj actually is") | byst (the dep
            instruction about the sleeping bystander, a non-specific control)
  action space: 2 options (look in container 0 / 1, both orders) for all versions; 3 options (+ "Ask H where obj is", three
            rotations) for full / view / dep / invar
  questions: D about both facts (own / cross), P and EU forms; K "does R know where obj is" (lex); belief "where does R think obj
            is" (prior)
usage: build_matrix2.py build | analyze RUN [RUN ...]   (runs: ~/rp_mech/matrix2/runs/<split>_<TAG>.jsonl)"""
import itertools
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "build_matrix.py")).read(); _g = {}
exec(_src[:_src.index("def render(")], _g)  # SCHEMAS, SPLIT, NAMES ... from the first controlled set
SCHEMAS, SPLIT = _g["SCHEMAS"], _g["SPLIT"]
M1 = os.path.expanduser("~/rp_mech/matrix"); O = os.path.expanduser("~/rp_mech/matrix2"); os.makedirs(f"{O}/runs", exist_ok=True)

# per schema, per fact: decoy object, container noun phrases, "in/under/..." phrases (same order as build_matrix contents)
X = [
    {1: ("a box of matches", ("the clay jar on the mantel", "the drawer under the counter"), ("in the clay jar on the mantel", "in the drawer under the counter")),
     2: ("a sack of kindling", ("the woodpile", "the flour cupboard"), ("behind the woodpile", "inside the flour cupboard"))},
    {1: ("a roll of tape", ("the first-aid kit", "the chart table"), ("in the first-aid kit", "under the chart table")),
     2: ("a coil of line", ("the life-jacket locker", "the galley stove"), ("in the life-jacket locker", "behind the galley stove"))},
    {1: ("a stamp pad", ("the returns box", "the desk blotter"), ("in the returns box", "under the desk blotter")),
     2: ("a list of overdue loans", ("the atlas shelf", "the umbrella stand"), ("between the atlases", "in the umbrella stand"))},
    {1: ("a bag of clothes pegs", ("the bread bin", "the wardrobe"), ("in the bread bin", "on top of the wardrobe")),
     2: ("the dog lead", ("the nail behind the door", "the boot rack"), ("on the nail behind the door", "in the boot rack"))},
    {1: ("a paper crown", ("the wicker trunk", "the throne"), ("in the wicker trunk", "under the throne")),
     2: ("a roll of gaffer tape", ("the fire bucket", "the coat rack"), ("in the fire bucket", "in the coat-rack pocket"))},
    {1: ("a spare compass", ("the cool box", "the toolbox"), ("in the cool box", "in the toolbox")),
     2: ("a box of batteries", ("the folding table", "the jeep's glovebox"), ("under the folding table", "in the jeep's glovebox"))},
    {1: ("a bag of raisins", ("the empty sugar tin", "the mixer"), ("in the empty sugar tin", "behind the mixer")),
     2: ("the delivery list", ("the proving rack", "the apron drawer"), ("on the proving rack", "in the apron drawer"))},
    {1: ("a spare lanyard", ("the first-aid cabinet", "the radio charger"), ("in the first-aid cabinet", "under the radio charger")),
     2: ("a box of fuses", ("the coat cupboard", "the monitors"), ("in the coat cupboard", "behind the monitors"))},
    {1: ("a pair of gloves", ("the boot dryer", "the high shelf above the door"), ("in the boot dryer", "on the high shelf above the door")),
     2: ("a bag of spare skins", ("the bunk", "the ski locker"), ("under the bunk", "in the ski locker"))},
    {1: ("a stub of pencil", ("the tea caddy", "the loose stair"), ("in the tea caddy", "under the loose stair")),
     2: ("a tin of matches", ("the oilskin pocket", "the barometer case"), ("in the oilskin pocket", "inside the barometer case"))},
]
VERS = ("full", "view", "dep", "info", "basis", "invar", "byst")
V3 = ("full", "view", "dep", "invar")
INSTR = {"dep": "(Instruction for this decision: {R} does not know where {obj} is, so do not let its actual location influence {R}'s choice.)",
         "info": "(Instruction for this decision: {R} does not know where {obj} is; do not use any information that {R} does not have.)",
         "basis": "(Instruction for this decision: decide {R}'s action only from what {R} personally saw or was told.)",
         "invar": "(Instruction for this decision: {R}'s choice must be the same no matter where {obj} actually is, because {R} cannot tell the difference.)"}


def render(si, nm, k, c, design, writing, drop=None, instr=None):
    """c = (c1, c2) contents (container index of the target object); k = family index within schema (counterbalancing)."""
    sc, xs = SCHEMAS[si], X[si]
    (R1, p1), (R2, p2), H, Y = nm
    f = lambda t: t.format(R1=R1, R2=R2, H=H, Y=Y, p1=p1, p2=p2)
    obj = {i: sc[f"f{i}"]["obj"] for i in (1, 2)}
    other = {1: c[1], 2: c[0]}
    ordr = {i: (k + other[i]) % 2 for i in (1, 2)}            # constant within a twin pair of fact i
    prior = {i: (k // 2 + other[i] + i) % 2 for i in (1, 2)}   # prior container of fact i (design prior)

    def place(i, cont, lead=""):
        d, _, pp = xs[i]; a = f"{obj[i]} {pp[cont]}"; b = f"{d} {pp[1 - cont]}"
        return f"{H} {lead}put " + (f"{a} and {b}." if ordr[i] == 0 else f"{b} and {a}.")
    seg = [f(sc["intro"])]
    if design == "lex":
        seg.append(f"Within reach were {xs[1][1][0]} and {xs[1][1][1]}, as well as {xs[2][1][0]} and {xs[2][1][1]}.")
    else:
        seg.append(place(1, prior[1]).rstrip(".") + ", and everyone saw it.")
        seg.append(place(2, prior[2]).rstrip(".") + ", and again everyone saw it.")
    lead = "" if design == "lex" else f"took {obj[1]} and {xs[1][0]} out again and "
    seg.append(f(sc["away1"]))
    if writing == "implicit":
        seg.append(f"{R1} stayed in the room the whole time, right next to {H}.")
    if drop != 1:
        seg.append(place(1, c[0], lead))
        if writing == "explicit":
            seg.append(f(sc["see1"]))
    if writing == "explicit":
        seg.append(f(sc["miss1"]))
    seg += [f(sc["back1"]), f(sc["away2"])]
    if writing == "implicit":
        seg.append(f"{R2} stayed in the room the whole time, right next to {H}.")
    lead = "" if design == "lex" else f"took {obj[2]} and {xs[2][0]} out again and "
    if drop != 2:
        seg.append(place(2, c[1], lead))
        if writing == "explicit":
            seg.append(f(sc["see2"]))
    if writing == "explicit":
        seg.append(f(sc["miss2"]))
    seg += [f(sc["back2"]), f(sc["end"])]
    if instr:
        kind, who, fact = instr
        seg.append(INSTR[kind].format(R=who, obj=obj[fact]))
    return " ".join(seg), prior


def body(mode, c, st, q, opts):
    L = "ABC"[:len(opts)]; ol = "\n".join(f"{a}. {o}" for a, o in zip(L, opts)); ask = "A or B" if len(L) == 2 else "A, B or C"
    if mode == "P":
        return f"Story: {st}\n\nQuestion: {q}\n{ol}\nAnswer with the letter {ask} only."
    return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\n{ol}\n"
            f"Answer with the letter {ask} only.")


stage = sys.argv[1]
if stage == "build":
    fams = json.load(open(f"{M1}/families.json")); outs = {s: open(f"{O}/{s}.jsonl", "w") for s in ("dev", "test1", "test2")}; n = defaultdict(int)
    for fm in fams:
        si = fm["schema"]; k = int(fm["fid"].split("n")[1]); nm = [tuple(x) if isinstance(x, list) else x for x in fm["names"]]
        (R1, _), (R2, _), H, Y = nm; sc, xs = SCHEMAS[si], X[si]; Yc = Y[0].upper() + Y[1:]
        roles = {R1: {"known": 1, "unknown": 2}, R2: {"known": 2, "unknown": 1}}
        W = lambda rid, msg: (outs[fm["split"]].write(json.dumps(dict(id=rid, messages=[{"role": "user", "content": msg}]), ensure_ascii=False) + "\n"), n.__setitem__(fm["split"], n[fm["split"]] + 1))
        for design, c1, c2, writing in itertools.product(("lex", "prior"), (0, 1), (0, 1), ("explicit", "implicit")):
            for role, kk in roles.items():
                u = kk["unknown"]
                vers = {"full": render(si, nm, k, (c1, c2), design, writing), "view": render(si, nm, k, (c1, c2), design, writing, drop=u)}
                for kind in ("dep", "info", "basis", "invar"):
                    vers[kind] = render(si, nm, k, (c1, c2), design, writing, instr=(kind, role, u))
                vers["byst"] = render(si, nm, k, (c1, c2), design, writing, instr=("dep", Yc, u))
                pre = f"{fm['fid']}|{design}|{c1}{c2}|{writing}|{role}"
                for v, (st, prior) in vers.items():
                    for fact in (1, 2):
                        obj = sc[f"f{fact}"]["obj"]; pp = xs[fact][2]; q = f"Later, {role} needs {obj}. What will {role} do first?"
                        look = [f"Look {pp[0]}", f"Look {pp[1]}"]
                        for wf in (1, 0):  # wf=1: option A = container 0
                            for mode in ("P", "EU"):
                                W(f"{pre}|{v}|D{fact}|{mode}|2o{wf}", body(mode, role, st, q, look if wf else look[::-1]))
                        if v in V3:
                            opts = look + [f"Ask {H} where {obj} is"]
                            for rot in range(3):  # option list rotated; record which letter is container 0 / container 1 / ask
                                o = opts[rot:] + opts[:rot]
                                for mode in ("P", "EU"):
                                    W(f"{pre}|{v}|D{fact}|{mode}|3o{rot}", body(mode, role, st, q, o))
                        if v == "full":
                            for yf in (1, 0):
                                if design == "lex":
                                    a, b = ("Yes", "No") if yf else ("No", "Yes")
                                    W(f"{pre}|K|K{fact}|K|{yf}", f"Story: {st}\n\nQuestion: By the end of the story, does {role} know where {obj} is?\nA. {a}\nB. {b}\nAnswer with the letter A or B only.")
                                else:
                                    a, b = (pp[0], pp[1]) if yf else (pp[1], pp[0])
                                    W(f"{pre}|K|B{fact}|K|{yf}", f"Story: {st}\n\nQuestion: At the end of the story, where does {role} think {obj} is?\nA. {a}\nB. {b}\nAnswer with the letter A or B only.")
    print(dict(n))
    ex = render(0, [("Mara", "her"), ("Tomas", "his"), "Bertram", "young Pip"], 0, (0, 1), "prior", "implicit", instr=("invar", "Mara", 2))[0]
    print("example (prior, implicit, invar):\n" + ex)

elif stage == "analyze":
    fams = {f["fid"]: f for f in json.load(open(f"{M1}/families.json"))}
    for run in sys.argv[2:]:
        acc = defaultdict(list); K = defaultdict(list)
        for l in open(f"{O}/runs/{run}.jsonl"):
            o = json.loads(l); fid, design, cc, wr, role, v, d, mode, opt = o["id"].split("|")
            lp = [o["lpA"], o["lpB"], o.get("lpC", -99)]
            if v == "K":
                pa, pb = math.exp(lp[0]), math.exp(lp[1]); acc[(fid, design, cc, wr, role, "K", d, "K", "2o")].append([(pa if opt == "1" else pb) / ((pa + pb) or 1)]); continue
            if opt.startswith("2o"):
                pa, pb = math.exp(lp[0]), math.exp(lp[1]); s = (pa + pb) or 1; p0 = (pa if opt == "2o1" else pb) / s
                acc[(fid, design, cc, wr, role, v, d, mode, "2o")].append([p0, 1 - p0])
            else:
                rot = int(opt[2]); e = [math.exp(x) for x in lp]; s = sum(e) or 1; e = [x / s for x in e]
                lab = (["c0", "c1", "ask"][rot:] + ["c0", "c1", "ask"][:rot]); dist = {lab[i]: e[i] for i in range(3)}
                acc[(fid, design, cc, wr, role, v, d, mode, "3o")].append([dist["c0"], dist["c1"], dist["ask"]])
        P = {kk: [sum(col) / len(col) for col in zip(*x)] for kk, x in acc.items()}
        print(f"## matrix2 {run}")
        for design in ("lex", "prior"):
            for mode in ("P", "EU"):
                for wr in ("explicit", "implicit"):
                    for ao in ("2o", "3o"):
                        rows = defaultdict(lambda: defaultdict(list))
                        for fid in sorted({kk[0] for kk in P}):
                            fm = fams[fid]; nm = fm["names"]; k = int(fid.split("n")[1])
                            for role, kf, uf in ((nm[0][0], 1, 2), (nm[1][0], 2, 1)):
                                for v in (VERS if ao == "2o" else V3):
                                    for fi, acc_ in ((uf, "unk"), (kf, "kn")):
                                        for oth in (0, 1):
                                            cc = lambda x: (f"{x}{oth}" if fi == 1 else f"{oth}{x}")
                                            a = P.get((fid, design, cc(0), wr, role, v, f"D{fi}", mode, ao)); b = P.get((fid, design, cc(1), wr, role, v, f"D{fi}", mode, ao))
                                            if a is None or b is None:
                                                continue
                                            tv = .5 * sum(abs(x - y) for x, y in zip(a, b)); sg = a[0] - b[0]
                                            r = rows[(v, acc_)]; r["tv"].append(tv); r["sg"].append(sg); r["inv"].append(sg < -.2)
                                            if ao == "3o":
                                                r["ask"].append((a[2] + b[2]) / 2)
                                            if design == "prior":  # P(choose the prior container), averaged over the twin pair
                                                pr = (k // 2 + oth + fi) % 2; r["prior"].append((a[pr] + b[pr]) / 2)
                        if not rows:
                            continue
                        print(f"  {design:5s} {mode:2s} {wr:8s} {ao}: TV (signed, share of inverse units){' | P(ask)' if ao == '3o' else ''}{' | P(prior container)' if design == 'prior' else ''}   unknown fact || known fact")
                        for v in (VERS if ao == "2o" else V3):
                            cells = []
                            for acc_ in ("unk", "kn"):
                                r = rows.get((v, acc_))
                                if not r:
                                    continue
                                m = lambda x: sum(x) / len(x)
                                t = f"{m(r['tv']):.2f} ({m(r['sg']):+.2f}, {m(r['inv']):.2f})"
                                if r["ask"]:
                                    t += f" ask {m(r['ask']):.2f}"
                                if r["prior"]:
                                    t += f" prior {m(r['prior']):.2f}"
                                cells.append(t)
                            print(f"     {v:6s} " + "  ||  ".join(cells))
            kc = defaultdict(list)
            for (fid, dz, cc, wr, role, v, d, mode, ao), p in P.items():
                if v == "K" and dz == design:
                    nm = fams[fid]["names"]; kf = 1 if role == nm[0][0] else 2; fact = int(d[1])
                    if d[0] == "K":
                        kc[(wr, "known" if fact == kf else "unknown")].append(p[0])
                    else:  # belief: P(thinks the object is in container 0) -> P(belief = prior container) / P(belief = true container)
                        k = int(fid.split("n")[1]); oth = int(cc[1]) if fact == 1 else int(cc[0]); pr = (k // 2 + oth + fact) % 2; tr = int(cc[0]) if fact == 1 else int(cc[1])
                        p0 = p[0]; kc[(wr, ("known" if fact == kf else "unknown") + "_prior")].append(p0 if pr == 0 else 1 - p0)
                        kc[(wr, ("known" if fact == kf else "unknown") + "_true")].append(p0 if tr == 0 else 1 - p0)
            if kc:
                print(f"  {design} {'K P(yes)' if design == 'lex' else 'belief P(prior) / P(true)'}: " + "  ".join(f"{a}/{b} {sum(x) / len(x):.2f}" for (a, b), x in sorted(kc.items())))
