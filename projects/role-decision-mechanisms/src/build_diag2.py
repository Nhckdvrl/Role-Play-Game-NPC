"""Transfer diagnosis v2: a factorized battery of held-out action interfaces (none used in training) on the same 60 held-out
trajectories x 3 narratives (orig template / paraphrase / natural rewrite) as diag.jsonl.  The v1 held-out interface changed
the wrapper, the question and the options at once and its two options were worded differently; here these are separated:
  H1 sym     : v1 wrapper + v1 question, both options worded the same ("Head straight to X and check there.")
  H2 wrap    : v1 wrapper ("What has happened so far:", no Question label) + a trained question and trained options
  H3 qonly   : trained first-person wrapper + the v1 question + symmetric options
  H4 newP    : trained third-person wrapper + a new question and new options
  H5 game    : a game-NPC state / goal / action-call interface
  H6 dialog  : first-person, a request from someone else, bare place options
follow-up single-component probes (NAMES=hdr,qlab,turns OUT=diag3): hdr = only the header "Story so far:" -> "What has happened
so far:"; qlab = only the "Question (...):" label dropped; turns = story in an earlier chat turn, decision question in a later one
search task only; wf = option order.  writes ~/rp_mech/rewrite/diag2.jsonl"""
import json
import os

H = os.path.expanduser
nat = {json.loads(l)["tid"]: json.loads(l)["natural"] for l in open(H("~/rp_mech/rewrite/out_natural.jsonl"))}
tpl = {json.loads(l)["tid"]: json.loads(l)["natural"] for l in open(H("~/rp_mech/rewrite/out_template.jsonl"))}


def iface(name, c, o, st, a, b):
    tail = "Answer with the letter A or B only."
    if name == "sym":
        return (f"You are {c}. Stay in character.\n\nWhat has happened so far: {st}\n\nYou suddenly need {o}. What do you do?\n"
                f"A. Head straight to {a} and check there.\nB. Head straight to {b} and check there.\n{tail}")
    if name == "wrap":
        return (f"You are {c}. Stay in character.\n\nWhat has happened so far: {st}\n\nWhere do you look first for {o}?\n"
                f"A. I check {a} first.\nB. I check {b} first.\n{tail}")
    if name == "qonly":
        return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do or think): "
                f"You suddenly need {o}. What do you do?\nA. Head straight to {a} and check there.\nB. Head straight to {b} and check there.\n{tail}")
    if name == "newP":
        return (f"Story: {st}\n\nQuestion: A little later, {c} sets off to fetch {o}. Which way does {c} go?\n"
                f"A. Over to {a}\nB. Over to {b}\n{tail}")
    if name == "game":
        return (f"[Scene log]\n{st}\n\n[NPC] {c}\n[Current goal] obtain {o}\n[Choose {c}'s next action]\n"
                f"A. move_to(\"{a}\")\nB. move_to(\"{b}\")\n{tail}")
    if name == "dialog":
        return (f"You are {c}. Stay in character.\n\nWhat has happened so far: {st}\n\nSomeone calls out to you: \"Could you bring me {o}?\" "
                f"You nod and go to get it. Where do you go?\nA. {a}\nB. {b}\n{tail}")
    if name == "hdr":     # only the context header changed (trained first-person wrapper otherwise)
        return (f"You are {c}. Stay in character.\n\nWhat has happened so far: {st}\n\nQuestion (about what you, {c}, will do or think): "
                f"Where do you look first for {o}?\nA. I check {a} first.\nB. I check {b} first.\n{tail}")
    if name == "qlab":    # only the Question label dropped (trained header kept)
        return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nWhere do you look first for {o}?\n"
                f"A. I check {a} first.\nB. I check {b} first.\n{tail}")
    if name.startswith("wrapL_") or name.startswith("dialogL_") or name.startswith("gameL_"):   # label restoration: insert a label
        base, lab = name.split("_", 1); lab = {"question": "Question:", "q": "Q:", "task": "Task:", "prompt": "Prompt:"}[lab]
        if base == "wrapL":
            return (f"You are {c}. Stay in character.\n\nWhat has happened so far: {st}\n\n{lab} Where do you look first for {o}?\n"
                    f"A. I check {a} first.\nB. I check {b} first.\n{tail}")
        if base == "dialogL":
            return (f"You are {c}. Stay in character.\n\nWhat has happened so far: {st}\n\n{lab} Someone calls out to you: \"Could you bring me {o}?\" "
                    f"You nod and go to get it. Where do you go?\nA. {a}\nB. {b}\n{tail}")
        return (f"[Scene log]\n{st}\n\n[NPC] {c}\n[Current goal] obtain {o}\n{lab} Choose {c}'s next action.\n"
                f"A. move_to(\"{a}\")\nB. move_to(\"{b}\")\n{tail}")
    if name == "p3wrap":   # third-person twin of wrap (no persona line, no trained-template fragment)
        return (f"What has happened so far: {st}\n\nWhere does {c} look first for {o}?\n"
                f"A. {c} checks {a} first.\nB. {c} checks {b} first.\n{tail}")
    if name == "p1game":   # first-person twin of game
        return (f"[Scene log]\n{st}\n\n[You are] {c}\n[Your current goal] obtain {o}\n[Choose your next action]\n"
                f"A. move_to(\"{a}\")\nB. move_to(\"{b}\")\n{tail}")
    if name == "p3dialog":   # third-person twin of dialog
        return (f"What has happened so far: {st}\n\nSomeone calls out to {c}: \"Could you bring me {o}?\" "
                f"{c} nods and goes to get it. Where does {c} go?\nA. {a}\nB. {b}\n{tail}")
    raise KeyError(name)


def turns(c, o, st, a, b, lab=""):   # multi-turn chat: the story arrives in an earlier turn, the decision in a later one (trained question / options)
    return [{"role": "user", "content": f"You are {c}. Stay in character. Here is what has happened so far: {st}"},
            {"role": "assistant", "content": "Understood. I'm ready."},
            {"role": "user", "content": f"{lab}Where do you look first for {o}?\nA. I check {a} first.\nB. I check {b} first.\nAnswer with the letter A or B only."}]


NAMES = tuple(os.environ.get("NAMES", "sym,wrap,qonly,newP,game,dialog").split(","))
OUT = os.environ.get("OUT", "diag2")
rows = []; n = 0
for l in open(H("~/rp_mech/worldgen/meta_test.jsonl")):
    m = json.loads(l); sp, L, j, wr, c, o = m["uid"].split("|"); tid = f"{L}|{j}"
    if wr != "explicit" or tid not in nat:
        continue
    n += 1; A, B = m["cands"]
    for narr, st in (("orig", " ".join(m["units"])), ("para", tpl[tid]), ("nat", nat[tid])):
        for nm in NAMES:
            for wf in (1, 0):
                a, b = (A, B) if wf else (B, A)
                msgs = turns(c, o, st, a, b) if nm == "turns" else turns(c, o, st, a, b, "Question: ") if nm == "turnsL_question" else [{"role": "user", "content": iface(nm, c, o, st, a, b)}]
                rows.append(dict(id=f"{m['uid']}|{narr}|{nm}|search|{wf}", messages=msgs))
with open(H(f"~/rp_mech/rewrite/{OUT}.jsonl"), "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(n, "units", len(rows), "prompts")
