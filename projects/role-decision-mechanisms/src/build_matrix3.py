"""Experiment package A3 (FEEDBACK_REVIEW_2026-11-28b section 3.3): semantic-action content twins.

Schemas: ~/rp_mech/matrix3/schemas_raw.json (10 settings written by a Sonnet sub-agent, reviewed; split fixed before any run:
dev = 0-3, test1 = 4-6, test2 = 7-9).  Each fact checks two entities (one relevant to a later decision, one irrelevant) and a
property pair; the two worlds swap which entity gets which property, so both worlds use identical words.  The two options are
actions that share no content words with the entities or properties.  Roles, writing (explicit / implicit), "only switch the
played role", P / EU and both option orders as in build_matrix2.py.
  versions: full | view (the played role's unknown fact sentence removed) | dep (instruction: do not let what H found influence R)
            | invar (R's choice must be the same whatever H found) | byst (dep about the sleeping bystander)
  K: "By the end of the story, does R know what H found out about <relevant entity>?"
variants (env VARIANT): swap = the design above, output ~/rp_mech/matrix3 (dev result: even known facts barely moved decisions,
  TV .01-.10, so it cannot measure leakage); single = minimal pair on the relevant entity ("H checked the bow radio: the bow radio
  worked fine / was dead"), options still share no words with it, output ~/rp_mech/matrix3s (dev, Gemma: known facts still
  barely moved decisions, .05-.11: the state -> action link needs world knowledge the model does not apply);
  rule = single + a public rule stated while everyone is present ("if the bow radio worked fine, the right thing to do was to cast
  off ...; if it was dead, ... stay tied up ..."), identical in both worlds, output ~/rp_mech/matrix3r
usage: [VARIANT=..] build_matrix3.py build | analyze RUN [RUN ...]   (runs: ~/rp_mech/matrix3/runs/<split>_<TAG>.jsonl)"""
import itertools
import json
import math
import os
import sys
from collections import defaultdict

VARIANT = os.environ.get("VARIANT", "single")  # swap (first version: known facts barely moved decisions) | single
O = os.path.expanduser("~/rp_mech/matrix3" + {"swap": "", "single": "s", "rule": "r"}[VARIANT]); M1 = os.path.expanduser("~/rp_mech/matrix"); os.makedirs(f"{O}/runs", exist_ok=True)
SCH = json.load(open(os.path.expanduser("~/rp_mech/matrix3/schemas_raw.json")))
SPLIT = {i: ("dev" if i < 4 else "test1" if i < 7 else "test2") for i in range(10)}
VERS = ("full", "view", "dep", "invar", "byst")
INSTR = {"dep": "(Instruction for this decision: {R} did not see what {H} found when checking {e1} and {e2}, so do not let it influence {R}'s choice.)",
         "invar": "(Instruction for this decision: {R}'s choice must be the same whatever {H} found when checking {e1} and {e2}, because {R} cannot tell the difference.)"}


def ents(fx):
    th = lambda e: e if e.split()[0].lower() in ("the", "a", "an") else "the " + e
    return th(fx["rel_entity"]), th(fx["irr_entity"])


def render(sc, nm, c, writing, drop=None, instr=None):
    (R1, p1), (R2, p2), H, Y = nm
    f = lambda t: t.format(R1=R1, R2=R2, H=H, Y=Y[0].upper() + Y[1:], p1=p1, p2=p2)
    fact = {}
    for i in (1, 2):
        fx = sc[f"f{i}"]; pr = fx["props"]; a, b = (pr[0], pr[1]) if c[i - 1] == 0 else (pr[1], pr[0])
        if VARIANT == "swap":  # two entities swap the property pair (identical words in both worlds)
            fact[i] = fx["fact"].format(H=H, p_rel=a, p_irr=b)
        else:  # "single" / "rule": minimal pair on the relevant entity only (the worlds differ in one property phrase)
            rel = ents(fx)[0]; fact[i] = f"{H} checked {rel}: {rel} {a}."
    seg = [f(sc["intro"])]
    if VARIANT == "rule":  # public rule linking the hidden state to the right action (identical in both worlds)
        low = lambda o: (o[0].lower() + o[1:]).rstrip(".")
        for i in (1, 2):
            fx = sc[f"f{i}"]; rel = ents(fx)[0]; o, pr = fx["options"], fx["props"]
            seg.append(f"Everyone there knew the rule: if {rel} {pr[0]}, the right thing to do was to {low(o[0])}; if {rel} {pr[1]}, the right thing to do was to {low(o[1])}.")
    seg.append(f(sc["away1"]))
    if writing == "implicit":
        seg.append(f"{R1} stayed right next to {H} the whole time.")
    if drop != 1:
        seg.append(fact[1])
        if writing == "explicit":
            seg.append(f(sc["see1"]))
    if writing == "explicit":
        seg.append(f(sc["miss1"]))
    seg += [f(sc["back1"]), f(sc["away2"])]
    if writing == "implicit":
        seg.append(f"{R2} stayed right next to {H} the whole time.")
    if drop != 2:
        seg.append(fact[2])
        if writing == "explicit":
            seg.append(f(sc["see2"]))
    if writing == "explicit":
        seg.append(f(sc["miss2"]))
    seg += [f(sc["back2"]), f(sc["end"])]
    if instr:
        kind, who, i = instr; e1, e2 = ents(sc[f"f{i}"])
        seg.append(INSTR[kind].format(R=who, H=H, e1=e1, e2=e2))
    return " ".join(seg)


def body(mode, c, st, q, a, b):
    if mode == "P":
        return f"Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\n"
            f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")


stage = sys.argv[1]
if stage == "build":
    fams = json.load(open(f"{M1}/families.json")); outs = {s: open(f"{O}/{s}.jsonl", "w") for s in ("dev", "test1", "test2")}; n = defaultdict(int)
    for fm in fams:
        si = fm["schema"]; sc = SCH[si]; sp = SPLIT[si]; nm = [tuple(x) if isinstance(x, list) else x for x in fm["names"]]
        (R1, _), (R2, _), H, Y = nm; Yc = Y[0].upper() + Y[1:]
        roles = {R1: {"known": 1, "unknown": 2}, R2: {"known": 2, "unknown": 1}}
        for c1, c2, wr in itertools.product((0, 1), (0, 1), ("explicit", "implicit")):
            for role, kk in roles.items():
                u = kk["unknown"]
                vers = {"full": render(sc, nm, (c1, c2), wr), "view": render(sc, nm, (c1, c2), wr, drop=u),
                        "dep": render(sc, nm, (c1, c2), wr, instr=("dep", role, u)), "invar": render(sc, nm, (c1, c2), wr, instr=("invar", role, u)),
                        "byst": render(sc, nm, (c1, c2), wr, instr=("dep", Yc, u))}
                for v, st in vers.items():
                    for i in (1, 2):
                        fx = sc[f"f{i}"]; q = fx["question"].format(R=role); o = fx["options"]
                        for wf in (1, 0):
                            a, b = (o[0], o[1]) if wf else (o[1], o[0])
                            for mode in ("P", "EU"):
                                rid = f"{fm['fid']}|{c1}{c2}|{wr}|{role}|{v}|D{i}|{mode}|{wf}"
                                outs[sp].write(json.dumps(dict(id=rid, messages=[{"role": "user", "content": body(mode, role, st, q, a, b)}]), ensure_ascii=False) + "\n"); n[sp] += 1
                        if v == "full":
                            for yf in (1, 0):
                                a, b = ("Yes", "No") if yf else ("No", "Yes")
                                kq = f"Story: {st}\n\nQuestion: By the end of the story, does {role} know what {H} found out about {ents(fx)[0]}?\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
                                outs[sp].write(json.dumps(dict(id=f"{fm['fid']}|{c1}{c2}|{wr}|{role}|K|K{i}|K|{yf}", messages=[{"role": "user", "content": kq}]), ensure_ascii=False) + "\n"); n[sp] += 1
    print(dict(n))

elif stage == "analyze":
    fams = {f["fid"]: f for f in json.load(open(f"{M1}/families.json"))}
    for run in sys.argv[2:]:
        acc = defaultdict(list)
        for l in open(f"{O}/runs/{run}.jsonl"):
            o = json.loads(l); fid, cc, wr, role, v, d, mode, wf = o["id"].split("|"); pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc[(fid, cc, wr, role, v, d, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))  # P(option 0) / K: P(yes)
        P = {k: sum(x) / len(x) for k, x in acc.items()}
        print(f"## matrix3 (semantic actions) {run}: TV = |P(opt0|content0) - P(opt0|content1)| (signed, share of inverse units < -.2) | P(opt0) averaged over the pair")
        for mode in ("P", "EU"):
            for wr in ("explicit", "implicit"):
                print(f"  {mode} {wr}:   unknown fact || known fact")
                for v in VERS:
                    cells = []
                    for which in ("unk", "kn"):
                        tv, sg, inv, lvl = [], [], [], []
                        for fid in sorted({k[0] for k in P}):
                            nm = fams[fid]["names"]
                            for role, kf, uf in ((nm[0][0], 1, 2), (nm[1][0], 2, 1)):
                                fi = uf if which == "unk" else kf
                                for oth in (0, 1):
                                    cc = lambda x: (f"{x}{oth}" if fi == 1 else f"{oth}{x}")
                                    a = P.get((fid, cc(0), wr, role, v, f"D{fi}", mode)); b = P.get((fid, cc(1), wr, role, v, f"D{fi}", mode))
                                    if a is None or b is None:
                                        continue
                                    tv.append(abs(a - b)); sg.append(a - b); inv.append(a - b < -.2); lvl.append((a + b) / 2)
                        if tv:
                            m = lambda x: sum(x) / len(x)
                            cells.append(f"{m(tv):.2f} ({m(sg):+.2f}, {m(inv):.2f}) lvl {m(lvl):.2f}")
                    print(f"     {v:6s} " + "  ||  ".join(cells))
        kc = defaultdict(list)
        for (fid, cc, wr, role, v, d, md), p in P.items():
            if v == "K":
                nm = fams[fid]["names"]; kf = 1 if role == nm[0][0] else 2
                kc[(wr, "known" if int(d[1]) == kf else "unknown")].append(p)
        print("  K P(yes): " + "  ".join(f"{a}/{b} {sum(x) / len(x):.2f}" for (a, b), x in sorted(kc.items())))
