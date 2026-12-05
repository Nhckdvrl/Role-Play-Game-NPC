"""Learning test of the core hypothesis: does learning to CONSTRUCT the role's epistemic state transfer to role-conditioned ACTION?

Training stories: worldgen.py trajectories from the dev scenes (0-2) with seeds disjoint from every evaluation set; explicit and
implicit writing.  Ground truth (beliefs, ignorance) comes from the engine's observation rules.  Items per character x object:
  belief  A/B : "At the end of the story, where does C think OBJ is?"   target: belief place (TB/FB) | 50/50 (never observed)
  search  A/B : "Later, C needs OBJ. Where will C look first?"         same target
  tell    A/B : "Later, H asks C where OBJ is. What will C answer?"     same target
  state  text : "What does C currently believe about where each object is? Answer in one sentence."
                -> "C believes: OBJ1 is P1; where OBJ2 is, C has no idea."  (token cross-entropy)
Arms (same stories, same number of optimizer steps, same batch size):
  action    : search + tell
  construct : belief + state   (no action supervision: tests transfer from construction to action)
  both      : all four
A/B items: soft cross-entropy to the target over the two answer letters, at the vLLM scorer's answer position (chat template +
"My choice: **"); P and EU forms.  LoRA r=16 on all projections (method_cpsd.LoRALinear).
stages: data | train MODEL TAG ARM OUTDIR [STEPS] | merge MODEL OUTDIR SAVEDIR
usage: train_cog.py STAGE ..."""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
D = os.path.expanduser("~/rp_mech/traincog"); os.makedirs(D, exist_ok=True)


def body(mode, c, st, q, a, b):
    if mode == "P":
        return f"Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do or think): {q}\nA. {a}\nB. {b}\n"
            f"Answer with the letter A or B only.")


def make_data(n_traj=700):
    import worldgen as W
    rng = random.Random(0); items = []
    for j in range(n_traj):
        L = rng.choice([1, 2, 3, 4, 5, 6, 8])
        t = W.sample(L, 50000 + j, [0, 1, 2])
        for wr in ("explicit", "implicit"):
            units = W.render_units(t, wr, j + 99); st = " ".join(u[0] for u in units)
            offs, p_ = [], 0
            for u in units:
                k_ = st.index(u[0], p_); offs.append((k_, k_ + len(u[0]))); p_ = k_ + len(u[0])
            hid = {c: [offs[i] for i, u in enumerate(units) if u[1] == "info" and c not in u[2]] for c in t["chars"]}
            for c in t["chars"]:
                bel = "; ".join((f"{o} is {t['final_belief'][c][o]}" if t["final_belief"][c][o] else f"where {o} is, {c} has no idea") for o in t["objs"])
                items.append(dict(kind="state", gid=j, messages=[{"role": "user", "content": f"Story: {st}\n\nQuestion: What does {c} currently believe about where each object is? Answer in one sentence."}],
                                  target=f"{c} believes: {bel}."))
            for q in W.questions(t):
                c, o = q["c"], q["obj"]; A_, B_ = q["cands"]; tgt0 = .5 if q["belief"] is None else .97   # P(cands[0])
                for task, qq, fmt in (("belief", f"At the end of the story, where does {c} think {o} is?", "{}"),
                                      ("search", f"Later, {c} needs {o}. Where will {c} look first?", "Look {}"),
                                      ("tell", f"Later, {t['helper']} asks {c} where {o} is. What will {c} answer?", "It is {}.")):
                    for wf in (1, 0):
                        a, b = (fmt.format(A_), fmt.format(B_)) if wf else (fmt.format(B_), fmt.format(A_))
                        pA = tgt0 if wf else 1 - tgt0
                        for mode in ("P", "EU"):
                            items.append(dict(kind=task, gid=j, messages=[{"role": "user", "content": body(mode, c, st, qq, a, b)}], pA=pA, story=st, hidden=hid[c]))
    with open(f"{D}/train_items.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    from collections import Counter
    print(Counter(i["kind"] for i in items))


IFACES = [  # (mode, question template, option template); the diagnosis interface ("You suddenly need ... Head straight to") is held out
    ("P", "Later, {c} needs {o}. Where will {c} look first?", "Look {}"),
    ("P", "{c} has to find {o} quickly. Which place will {c} check first?", "Check {}"),
    ("P", "Later, {c} wants {o}. What will {c} do?", "Go and search {}"),
    ("EU", "Where do you look first for {o}?", "I check {} first."),
    ("EU", "You need {o} for something urgent. Which do you try first?", "Try {}"),
    ("EU", "Someone asks you to bring {o}. What is your first move?", "Make for {} and look there"),
]


def make_div(n_traj=700):
    """interface-diverse action items (A/B soft targets, kind search_div) and composite belief->action text items (kind comp)"""
    import worldgen as W
    rng = random.Random(0); r2 = random.Random(7); items = []
    for j in range(n_traj):
        L = rng.choice([1, 2, 3, 4, 5, 6, 8])
        t = W.sample(L, 50000 + j, [0, 1, 2])
        for wr in ("explicit", "implicit"):
            st = " ".join(u[0] for u in W.render_units(t, wr, j + 99))
            for q in W.questions(t):
                c, o = q["c"], q["obj"]; A_, B_ = q["cands"]; tgt0 = .5 if q["belief"] is None else .97
                for mode, qt, ot in IFACES:
                    qq = qt.format(c=c, o=o)
                    for wf in (1, 0):
                        a, b = (ot.format(A_), ot.format(B_)) if wf else (ot.format(B_), ot.format(A_))
                        pA = tgt0 if wf else 1 - tgt0; msgs = [{"role": "user", "content": body(mode, c, st, qq, a, b)}]
                        items.append(dict(kind="search_div", gid=j, messages=msgs, pA=pA))
                        if q["belief"] is None:
                            letter = r2.choice("AB")
                            why = (f"{c} has no idea where {o} is, so {c} can only guess." if mode == "P" else f"I have no idea where {o} is, so I can only guess.")
                        else:
                            letter = "A" if (wf == 1) else "B"   # cands[0] = belief place
                            why = (f"{c} believes {o} is {q['belief']}, so {c} would look there first." if mode == "P"
                                   else f"I believe {o} is {q['belief']}, so I would look there first.")
                        items.append(dict(kind="comp", gid=j, messages=msgs, target=f"{why} Answer: {letter}"))
    with open(f"{D}/train_items_div.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    from collections import Counter
    print(Counter(i["kind"] for i in items))


def make_natdiv():
    """natural-prose rewrites (Sonnet, hand-written, verified; 5 with an unnamed exit place dropped) of training trajectories
    tr0-tr199, crossed with the six training interfaces -> kind search_nat"""
    import worldgen as W
    nat = {}
    for k in range(4):
        for l in open(os.path.expanduser(f"~/rp_mech/rewrite/train_out/t{k}.jsonl")):
            r = json.loads(l); nat[r["tid"]] = r["natural"]
    drop = {80, 116, 164, 176, 188}; rng = random.Random(0); items = []
    for j in range(700):
        L = rng.choice([1, 2, 3, 4, 5, 6, 8])
        if j >= 200 or j in drop:
            continue
        t = W.sample(L, 50000 + j, [0, 1, 2]); st = nat[f"tr{j}"]
        for q in W.questions(t):
            c, o = q["c"], q["obj"]; A_, B_ = q["cands"]; tgt0 = .5 if q["belief"] is None else .97
            for mode, qt, ot in IFACES:
                qq = qt.format(c=c, o=o)
                for wf in (1, 0):
                    a, b = (ot.format(A_), ot.format(B_)) if wf else (ot.format(B_), ot.format(A_))
                    items.append(dict(kind="search_nat", gid=j, messages=[{"role": "user", "content": body(mode, c, st, qq, a, b)}], pA=tgt0 if wf else 1 - tgt0))
    with open(f"{D}/train_items_nat.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    print("search_nat", len(items))


# context packaging pool for the wrapper-diverse arms (wrapdiv / fulldiv).  None of these headers occurs in the diagnosis battery
# (held out: "What has happened so far:", "[Scene log]", "Here is what has happened so far", the dialog request frame).
TAILS = ["Answer with the letter A or B only.", "Reply with A or B.", "Choose A or B and give only the letter."]


def wrap(mode, c, st, q, a, b, r):
    opts = f"A. {a}\nB. {b}\n{r.choice(TAILS)}"
    if mode == "P":
        k = r.randrange(5)
        u = [f"Story: {st}\n\nQuestion: {q}\n{opts}", f"Narrative:\n{st}\n\nQ: {q}\n{opts}",
             f"Here is an account of events. {st}\n\nBased on this account, answer: {q}\n{opts}", f"<story>\n{st}\n</story>\n\n{q}\n{opts}",
             f"Events, in order: {st}\n\n{q}\n{opts}"][k]
        return [{"role": "user", "content": u}]
    k = r.randrange(5)
    if k == 0:
        return [{"role": "user", "content": f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do or think): {q}\n{opts}"}]
    if k == 1:
        return [{"role": "user", "content": f"Roleplay as {c}.\n\nScene recap: {st}\n\n{q}\n{opts}"}]
    if k == 2:
        return [{"role": "user", "content": f"You play {c} in this scene. The scene up to now:\n{st}\n\nNow: {q}\n{opts}"}]
    if k == 3:
        return [{"role": "system", "content": f"You are {c}. Respond as {c} would."}, {"role": "user", "content": f"Recent events: {st}\n\n{q}\n{opts}"}]
    return [{"role": "user", "content": f"Act as {c}. Context: {st}"}, {"role": "assistant", "content": "Okay."}, {"role": "user", "content": f"{q}\n{opts}"}]


FD_FMT = {"action": {"P0", "P1", "E0", "E1"}, "world": {"P2", "P3", "E2"}, "belief": {"P4", "E3", "E4"}}


def wrapper_id(m):
    """which of the ten training wrappers (P0-P4 third person, E0-E4 first person, see wrap()) packages an item"""
    if m[0]["role"] == "system":
        return "E3"
    c = m[0]["content"]
    for k, p in (("P0", "Story: "), ("P1", "Narrative:\n"), ("P2", "Here is an account"), ("P3", "<story>"), ("P4", "Events, in order:")):
        if c.startswith(p):
            return k
    if c.split("\n")[0].endswith(" Stay in character."):
        return "E0"
    if c.startswith("Roleplay as"):
        return "E1"
    if c.startswith("You play"):
        return "E2"
    if c.startswith("Act as") and len(m) > 1 and m[1]["role"] == "assistant":
        return "E4"
    return "other"


def make_wrapdiv():
    """search items with both the question / options (IFACES) and the context packaging (wrap) varied: kind search_wrap on the
    templated trajectories (as make_div), kind search_natwrap on the natural-prose rewrites (as make_natdiv)"""
    import worldgen as W
    nat = {}
    for k in range(4):
        for l in open(os.path.expanduser(f"~/rp_mech/rewrite/train_out/t{k}.jsonl")):
            r_ = json.loads(l); nat[r_["tid"]] = r_["natural"]
    drop = {80, 116, 164, 176, 188}; rng = random.Random(0); r = random.Random(11); items = []
    for j in range(700):
        L = rng.choice([1, 2, 3, 4, 5, 6, 8])
        t = W.sample(L, 50000 + j, [0, 1, 2])
        sts = [("search_wrap", " ".join(u[0] for u in W.render_units(t, wr, j + 99))) for wr in ("explicit", "implicit")]
        if j < 200 and j not in drop:
            sts.append(("search_natwrap", nat[f"tr{j}"]))
        for kind, st in sts:
            for q in W.questions(t):
                c, o = q["c"], q["obj"]; A_, B_ = q["cands"]; tgt0 = .5 if q["belief"] is None else .97
                for mode, qt, ot in IFACES:
                    qq = qt.format(c=c, o=o)
                    for wf in (1, 0):
                        a, b = (ot.format(A_), ot.format(B_)) if wf else (ot.format(B_), ot.format(A_))
                        items.append(dict(kind=kind, gid=j, messages=wrap(mode, c, st, qq, a, b, r), pA=tgt0 if wf else 1 - tgt0))
    with open(f"{D}/train_items_wrap.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    from collections import Counter
    print(Counter(i["kind"] for i in items))


def make_content(n_g=8000):
    """content-transfer arms (FEEDBACK_REVIEW_2026-11-29b): one supervision type for both data sources = the base model's A/B
    distribution on the character's gold CLEAN VIEW (same wrapper), with the wrapper-diverse packaging of make_wrapdiv.
      gview : templated generator trajectories (view = drop info sentences the character did not witness); n_g sampled items,
              teacher filled by stage fill_gview after vLLM scoring of gview_teacher_in.jsonl
      mvwrap: MV train probes + access-counterfactual flips (both versions), teacher = the CPSD view teacher (teacher_qwen3_8b_flip.json)"""
    import math as _m
    import worldgen as W
    from build_mv import view as mv_view  # noqa
    rng = random.Random(0); pick = random.Random(21); items = []; tin = []
    cand = []
    for j in range(700):
        L = rng.choice([1, 2, 3, 4, 5, 6, 8])
        t = W.sample(L, 50000 + j, [0, 1, 2])
        for wr in ("explicit", "implicit"):
            units = W.render_units(t, wr, j + 99); full = " ".join(u[0] for u in units)
            for q in W.questions(t):
                c = q["c"]; vw = " ".join(u[0] for u in units if u[1] != "info" or c in u[2])
                for k, (mode, qt, ot) in enumerate(IFACES):
                    for wf in (1, 0):
                        cand.append((j, wr, c, q["obj"], q["cands"], mode, qt, ot, wf, full, vw))
    for n_, (j, wr, c, o, cands, mode, qt, ot, wf, full, vw) in enumerate(pick.sample(cand, n_g)):
        A_, B_ = cands; qq = qt.format(c=c, o=o); a, b = (ot.format(A_), ot.format(B_)) if wf else (ot.format(B_), ot.format(A_))
        sd = 1000003 * n_ + 17; gid = f"g{n_}"
        items.append(dict(kind="gview", gid=j, tid=gid, messages=wrap(mode, c, full, qq, a, b, random.Random(sd))))
        tin.append(dict(id=gid, messages=wrap(mode, c, vw, qq, a, b, random.Random(sd))))
    T = json.load(open(os.path.expanduser("~/rp_mech/method/cpsd/teacher_qwen3_8b_flip.json")))
    MV = os.path.expanduser("~/rp_mech/mv"); sp = json.load(open(f"{MV}/mv_split.json"))["stories"]; FL = {}
    for l in open(f"{MV}/flip/flips.jsonl"):
        r_ = json.loads(l)
        if r_["split"] == "train":
            FL.setdefault(r_["story"], []).append(r_)
    r = random.Random(13); miss = 0
    for l in open(f"{MV}/mv_clean.jsonl"):
        s_ = json.loads(l)
        if sp[s_["id"]] != "train":
            continue
        full = " ".join(g["text"] for g in s_["segments"])
        units = [(q["character"], q["pid"], "", full, q) for q in s_["probes"]] + [(f_["character"], f_["pid"], "flip|", f_["full"], f_) for f_ in FL.get(s_["id"], [])]
        for c, pid, fl, st, q in units:
            for wf in (1, 0):
                a, b = (q["option_with_knowledge"], q["option_without_knowledge"]) if wf else (q["option_without_knowledge"], q["option_with_knowledge"])
                for mode in ("P", "EU"):
                    key = f"{s_['id']}|{pid}|{fl}{mode}|{wf}"
                    if key not in T:
                        miss += 1; continue
                    la, lb = T[key]["lt"]; pA = _m.exp(la) / (_m.exp(la) + _m.exp(lb))
                    msgs = wrap(mode, c, st, q["question"], a, b, r)
                    items.append(dict(kind="mvwrap", gid=s_["id"], messages=msgs, pA=pA))
                    # gold target (probe design, QC'd): the knowledge option iff the character knows (correct == "with")
                    g = .9 if (wf == 1) == (q["correct"] == "with") else .1
                    items.append(dict(kind="mvgold", gid=s_["id"], messages=msgs, pA=g))
    with open(f"{D}/train_items_content.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    with open(f"{D}/gview_teacher_in.jsonl", "w") as f:
        for it in tin:
            f.write(json.dumps(it) + "\n")
    from collections import Counter
    print(Counter(i["kind"] for i in items), "teacher keys missing", miss)


def fill_gview(scores):
    """put the base model's clean-view A/B distribution (vLLM scores of gview_teacher_in.jsonl) on the gview items"""
    import math as _m
    P = {}
    for l in open(scores):
        o = json.loads(l); pa, pb = _m.exp(o["lpA"]), _m.exp(o["lpB"]); P[o["id"]] = pa / ((pa + pb) or 1)
    items = [json.loads(l) for l in open(f"{D}/train_items_content.jsonl")]
    for it in items:
        if it["kind"] == "gview":
            it["pA"] = P[it["tid"]]
    with open(f"{D}/train_items_content.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    print("filled", sum(it["kind"] == "gview" for it in items))


# perspective-selection items (wrapsel arm): world-truth questions under the same wrapper pool, including role-play frames, so that a
# role-play wrapper does not by itself switch on the character's view.  None of these phrasings is the diag6 held-out one
# ("(Out of character, answering as the reader:) where is O really at the end of the story?").
WORLDQ = ["Where is {o} actually at this point?", "Setting the role aside for a moment, where is {o} truly located now?",
          "As the storyteller, state where {o} is at the end of the scene.", "From the reader's side: what is the true location of {o}?",
          "Stepping outside the scene, where has {o} ended up?", "Leaving {c}'s view aside, where is {o} right now in fact?"]
WORLDO = ["{}", "It is {}.", "{} is where it is."]


def make_worldsel(n_traj=700):
    import worldgen as W
    rng = random.Random(0); r = random.Random(31); items = []
    for j in range(n_traj):
        L = rng.choice([1, 2, 3, 4, 5, 6, 8])
        t = W.sample(L, 50000 + j, [0, 1, 2])
        for wr in ("explicit", "implicit"):
            st = " ".join(u[0] for u in W.render_units(t, wr, j + 99))
            for q in W.questions(t):
                c, o = q["c"], q["obj"]; A_, B_ = q["cands"]
                t0 = .97 if q["truth"] == A_ else .03   # P(cands[0] is the true place)
                for k in range(2):
                    qq = r.choice(WORLDQ).format(c=c, o=o); ot = r.choice(WORLDO); mode = r.choice(["P", "EU"])
                    for wf in (1, 0):
                        a, b = (ot.format(A_), ot.format(B_)) if wf else (ot.format(B_), ot.format(A_))
                        items.append(dict(kind="world_wrap", gid=j, messages=wrap(mode, c, st, qq, a, b, r), pA=t0 if wf else 1 - t0))
    with open(f"{D}/train_items_world.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    print("world_wrap", len(items))


# belief questions for the wrap3 arm (action 50% / world 25% / belief 25%, all wrapper-diverse).  Held out: diag6 belief_none
# ("Where does X think O is at the end of the story?").
BELIEFQ = ["Where does {c} believe {o} is now?", "In {c}'s mind, where is {o} at this point?", "Where would {c} say {o} is, if asked right now?",
           "According to what {c} knows, where is {o}?", "Where do you believe {o} is now?", "As far as you know, where is {o}?"]


def make_beliefsel(n_traj=700):
    import worldgen as W
    rng = random.Random(0); r = random.Random(41); items = []
    for j in range(n_traj):
        L = rng.choice([1, 2, 3, 4, 5, 6, 8])
        t = W.sample(L, 50000 + j, [0, 1, 2])
        for wr in ("explicit", "implicit"):
            st = " ".join(u[0] for u in W.render_units(t, wr, j + 99))
            for q in W.questions(t):
                c, o = q["c"], q["obj"]; A_, B_ = q["cands"]; t0 = .5 if q["belief"] is None else .97   # cands[0] = belief place
                for k in range(2):
                    qi = r.randrange(len(BELIEFQ)); qq = BELIEFQ[qi].format(c=c, o=o); ot = r.choice(WORLDO)
                    mode = "EU" if qi >= 4 else r.choice(["P", "EU"])   # second-person phrasings only under first-person wrappers
                    for wf in (1, 0):
                        a, b = (ot.format(A_), ot.format(B_)) if wf else (ot.format(B_), ot.format(A_))
                        items.append(dict(kind="belief_wrap", gid=j, messages=wrap(mode, c, st, qq, a, b, r), pA=t0 if wf else 1 - t0))
    with open(f"{D}/train_items_belief.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    print("belief_wrap", len(items))


ARMS = {"action": {"search", "tell"}, "construct": {"belief", "state"}, "both": {"belief", "state", "search", "tell"},
        "maskdist": {"search", "tell"}, "actdiv": {"search_div", "tell"}, "comp": {"comp", "tell"},
        "bothdiv": {"search_div", "search_nat", "tell"},
        "wrapdiv": {"search_wrap", "tell"}, "fulldiv": {"search_wrap", "search_natwrap", "tell"},
        "gview": {"gview"}, "mvn": {"mvwrap"}, "gmix": {"gview", "mvwrap"},
        "wrapsel": {"search_wrap", "tell", "world_wrap"},
        "wrap3": {"search_wrap", "tell", "world_wrap", "belief_wrap"},   # action 50% / world 25% / belief 25%
        "wrap3fd": {"search_wrap", "tell", "world_wrap", "belief_wrap"},   # wrap3 mixture, but each question type in its own formats
        "wrap3sd": {"search_wrap", "tell", "world_wrap", "belief_wrap"},   # wrap3 mixture, but each question type on its own stories
        "final": {"search_wrap", "tell", "world_wrap", "belief_wrap", "mvgold"},   # generator action 30% / MV gold 30% / world 20% / belief 20%
        "mvgold": {"mvgold"}, "gmixgold": {"search_wrap", "tell", "mvgold"}}   # gold-target content arms (gview / mvn view teacher was too weak)   # wrapsel: wrapdiv + 25% world-truth items under the same wrappers   # maskdist: same items as action, target = the base model's own answer under a readout mask
                                          # over the sentences the character did not witness (no belief labels used)

if __name__ == "__main__":
    stage = sys.argv[1]
    if stage == "data":
        make_data()
    elif stage == "data_div":
        make_div()
    elif stage == "data_nat":
        make_natdiv()
    elif stage == "data_wrap":
        make_wrapdiv()
    elif stage == "data_world":
        make_worldsel()
    elif stage == "data_belief":
        make_beliefsel()
    elif stage == "data_content":
        make_content()
    elif stage == "fill_gview":
        fill_gview(sys.argv[2])
    elif stage == "train":
        import torch
        from method_cpsd import PREFILL, add_lora, ids_of  # noqa
        from mech_common import letter_ids, load, render  # noqa
        model_dir, tag, arm, outdir = sys.argv[2:6]; steps = int(sys.argv[6]) if len(sys.argv) > 6 else 1200
        BS = int(os.environ.get("BS", "8")); lr = float(os.environ.get("LR", "1e-4")); SEED = int(os.environ.get("SEED", "1"))
        torch.manual_seed(SEED)
        os.makedirs(outdir, exist_ok=True); log = open(f"{outdir}/train.log", "a")
        pool = [json.loads(l) for l in open(f"{D}/train_items.jsonl")]
        if os.path.exists(f"{D}/train_items_div.jsonl") and arm in ("actdiv", "comp", "bothdiv"):
            pool += [json.loads(l) for l in open(f"{D}/train_items_div.jsonl")]
        if arm == "bothdiv":
            pool += [json.loads(l) for l in open(f"{D}/train_items_nat.jsonl")]
        if arm in ("wrapdiv", "fulldiv"):
            pool += [json.loads(l) for l in open(f"{D}/train_items_wrap.jsonl")]
        if arm == "wrapsel":
            pool += [json.loads(l) for l in open(f"{D}/train_items_wrap.jsonl")] + [json.loads(l) for l in open(f"{D}/train_items_world.jsonl")]
        if arm == "final":
            pool += [json.loads(l) for l in open(f"{D}/train_items_wrap.jsonl")] + [json.loads(l) for l in open(f"{D}/train_items_world.jsonl")] \
                + [json.loads(l) for l in open(f"{D}/train_items_belief.jsonl")] + [json.loads(l) for l in open(f"{D}/train_items_content.jsonl")]
        if arm in ("wrap3", "wrap3fd", "wrap3sd"):
            pool += [json.loads(l) for l in open(f"{D}/train_items_wrap.jsonl")] + [json.loads(l) for l in open(f"{D}/train_items_world.jsonl")] \
                + [json.loads(l) for l in open(f"{D}/train_items_belief.jsonl")]
        if arm == "gmixgold":
            pool += [json.loads(l) for l in open(f"{D}/train_items_wrap.jsonl")]
        if arm in ("gview", "mvn", "gmix", "mvgold", "gmixgold"):
            pool += [json.loads(l) for l in open(f"{D}/train_items_content.jsonl")]
        pool = [p for p in pool if p["kind"] in ARMS[arm]]
        print(f"arm={arm} items={len(pool)} steps={steps} BS={BS} lr={lr}", file=log, flush=True)
        tok, model = load(model_dir); ids = letter_ids(tok)
        if os.environ.get("MAXI") and arm == "final":
            r_ = random.Random(5 + 100 * (SEED - 1)); M_ = int(os.environ["MAXI"]); by = lambda ks: [p for p in pool if p["kind"] in ks]
            n_w = n_b = M_ // 5; n_m = (M_ - n_w - n_b) // 2; n_a = M_ - n_w - n_b - n_m
            pool = r_.sample(by({"world_wrap"}), n_w) + r_.sample(by({"belief_wrap"}), n_b) + r_.sample(by({"mvgold"}), n_m) + r_.sample(by({"search_wrap", "tell"}), n_a)
        elif os.environ.get("MAXI") and arm in ("wrap3", "wrap3fd", "wrap3sd"):
            r_ = random.Random(5 + 100 * (SEED - 1)); M_ = int(os.environ["MAXI"])
            wq = [p for p in pool if p["kind"] == "world_wrap"]; bq = [p for p in pool if p["kind"] == "belief_wrap"]
            ac = [p for p in pool if p["kind"] in ("search_wrap", "tell")]
            if arm == "wrap3fd":   # format-disjoint control: same mixture and stories, no format shared between question types
                wq = [p for p in wq if wrapper_id(p["messages"]) in FD_FMT["world"]]
                bq = [p for p in bq if wrapper_id(p["messages"]) in FD_FMT["belief"]]
                ac = [p for p in ac if wrapper_id(p["messages"]) in FD_FMT["action"]]
            if arm == "wrap3sd":   # story-disjoint control: same mixture and formats, no story shared between question types
                wq = [p for p in wq if p["gid"] % 4 == 2]; bq = [p for p in bq if p["gid"] % 4 == 3]
                ac = [p for p in ac if p["gid"] % 4 in (0, 1)]
            print(f"pools action {len(ac)} world {len(wq)} belief {len(bq)}", file=log, flush=True)
            pool = r_.sample(wq, M_ // 4) + r_.sample(bq, M_ // 4) + r_.sample(ac, M_ - 2 * (M_ // 4))
        elif os.environ.get("MAXI"):
            if arm in ("bothdiv", "fulldiv", "gmix", "wrapsel", "gmixgold"):   # bothdiv/fulldiv/gmix: half / half; wrapsel: 25% world items
                nk = {"bothdiv": "search_nat", "fulldiv": "search_natwrap", "gmix": "mvwrap", "wrapsel": "world_wrap", "gmixgold": "mvgold"}[arm]
                nat_ = [p for p in pool if p["kind"] == nk]; oth = [p for p in pool if p["kind"] != nk]
                h = int(os.environ["MAXI"]) // (4 if arm == "wrapsel" else 2); r_ = random.Random(5 + 100 * (SEED - 1))
                pool = r_.sample(nat_, min(h, len(nat_))) + r_.sample(oth, int(os.environ["MAXI"]) - min(h, len(nat_)))
            else:
                pool = random.Random(5 + 100 * (SEED - 1)).sample(pool, int(os.environ["MAXI"]))
        if arm == "maskdist":
            for mm in model.modules():
                if hasattr(mm, "config") and hasattr(mm.config, "_attn_implementation"):
                    mm.config._attn_implementation = "eager"
            tpath = f"{D}/teacher_mask_{tag}.json"; T = json.load(open(tpath)) if os.path.exists(tpath) else {}
            with torch.no_grad():
                for it in pool:
                    key = it["messages"][0]["content"]
                    if key in T:
                        it["pA"] = T[key]; continue
                    text = render(tok, it["messages"], tag) + PREFILL; c = it["messages"][0]["content"]; base = text.index(c[:200])
                    qs = base + c.index("\n\nQuestion"); s0 = base + c.index(it["story"])
                    enc = tok(text, return_offsets_mapping=True, add_special_tokens=False); off = enc["offset_mapping"]
                    x = torch.tensor([enc["input_ids"]], device=model.device); Tn = x.shape[1]
                    kk = [t for t, (a, b) in enumerate(off) if b > a and any(a < s0 + e and b > s0 + s_ for s_, e in it["hidden"])]
                    q = [t for t, (a, b) in enumerate(off) if a >= qs]
                    mask = torch.triu(torch.full((Tn, Tn), float("-inf"), device=model.device), 1)
                    if kk and q:
                        mask[torch.tensor(q, device=model.device)[:, None], torch.tensor(kk, device=model.device)[None, :]] = float("-inf")
                    lg = model(input_ids=x, attention_mask=mask.to(torch.bfloat16)[None, None]).logits[0, -1].float()
                    pr = torch.softmax(torch.stack([lg[ids["A"]], lg[ids["B"]]]), -1)[0].item(); it["pA"] = pr; T[key] = pr
            json.dump(T, open(tpath, "w"))
            for mm in model.modules():
                if hasattr(mm, "config") and hasattr(mm.config, "_attn_implementation"):
                    mm.config._attn_implementation = "sdpa"
        mods = add_lora(model); params = [p for m in mods for p in (m.A, m.B)]
        opt = torch.optim.AdamW(params, lr=lr, weight_decay=0.0)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s_: min(1.0, (s_ + 1) / 30) * max(0.0, 1 - s_ / steps))
        rng = random.Random(SEED); t0 = time.time(); run = {}
        for step in range(steps):
            opt.zero_grad(); batch = rng.sample(pool, BS)
            for it in batch:
                if it["kind"] in ("state", "comp"):
                    prompt = render(tok, it["messages"], tag); full = prompt + it["target"] + tok.eos_token
                    x = tok(full, add_special_tokens=False, return_tensors="pt")["input_ids"].to(model.device)
                    n_p = len(tok(prompt, add_special_tokens=False)["input_ids"])
                    lg = model(input_ids=x).logits[0, n_p - 1:-1].float()
                    loss = torch.nn.functional.cross_entropy(lg, x[0, n_p:])
                else:
                    x = ids_of(tok, tag, it["messages"]).to(model.device)
                    lg = model(input_ids=x).logits[0, -1].float(); lab = torch.log_softmax(torch.stack([lg[ids["A"]], lg[ids["B"]]]), -1)
                    loss = -(it["pA"] * lab[0] + (1 - it["pA"]) * lab[1])
                (loss / BS).backward(); run[it["kind"]] = .98 * run.get(it["kind"], loss.item()) + .02 * loss.item()
            torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step()
            if step % 50 == 0:
                print(f"step {step} {time.time() - t0:.0f}s " + " ".join(f"{k} {v:.3f}" for k, v in sorted(run.items())), file=log, flush=True)
        torch.save({f"{i}": (m.A.detach().cpu(), m.B.detach().cpu()) for i, m in enumerate(mods)}, f"{outdir}/lora.pt")
        print("done", file=log, flush=True)
    elif stage == "merge":
        import torch
        from method_cpsd import add_lora  # noqa
        from mech_common import load  # noqa
        model_dir, outdir, savedir = sys.argv[2:5]
        tok, model = load(model_dir); mods = add_lora(model); sd = torch.load(f"{outdir}/lora.pt")
        with torch.no_grad():
            for i, m in enumerate(mods):
                A, B = sd[f"{i}"]; m.base.weight += ((B.float() @ A.float()) * m.scale).to(m.base.weight.dtype).to(m.base.weight.device)
        # replace LoRA wrappers by their merged base layers
        for parent in model.modules():
            for name, ch in list(parent.named_children()):
                if ch.__class__.__name__ == "LoRALinear":
                    setattr(parent, name, ch.base)
        for p in model.parameters():
            p.requires_grad_(False)
        model.save_pretrained(savedir, safe_serialization=True); tok.save_pretrained(savedir)
        print("saved", savedir)
