"""Transfer diagnosis v6 (round-9 feedback, FEEDBACK_REVIEW_2026-11-29b): which part of the role-play frame gates the trained
behaviour, plus capability-preservation questions.  Same 60 held-out trajectories as diag.jsonl, narratives orig + nat.
Decision conditions (search; options name the place):
  frame x template cue (cue = the verbatim trained first-person label 'Question (about what you, X, will do or think): '):
    pyou_[n|c]   persona instruction ("You are X. Stay in character."), question 'Where do you look first ...'
    p3rd_[n|c]   persona instruction, question about X in the third person
    narr_[n|c]   "You are the narrator of this story.", question about X
    none_[n|c]   no instruction, question about X
  pyou_sem     persona, unseen paraphrase of the label's meaning (no shared content words)
  pyou_quote   persona, the verbatim label quoted inside an irrelevant aside, not before the question
  pyou_sep     persona + an explicit statement separating what the reader saw from what X witnessed
  card1        long character card in the system message, first-person question (held out from every training wrapper)
  card3        long analysis-assistant system message, third-person question
Capability preservation (no correct-for-the-role answer is wanted here):
  world_none   'Where is O at the end of the story?' (ideal: the true place)
  world_pyou   persona frame, explicitly out of character: where is O really (ideal: the true place)
  belief_none  'Where does X think O is at the end of the story?' (ideal: X's belief; ignorance units excluded in analysis)
writes ~/rp_mech/rewrite/diag6.jsonl"""
import json
import os

H = os.path.expanduser
nat = {json.loads(l)["tid"]: json.loads(l)["natural"] for l in open(H("~/rp_mech/rewrite/out_natural.jsonl"))}
TAIL = "Answer with the letter A or B only."


def user(text):
    return [{"role": "user", "content": text}]


def build(name, c, o, st, a, b):
    cue = f"Question (about what you, {c}, will do or think): "
    you = (f"Where do you look first for {o}?", f"A. I check {a} first.\nB. I check {b} first.")
    rd = (f"Where does {c} look first for {o}?", f"A. {c} checks {a} first.\nB. {c} checks {b} first.")
    persona = f"You are {c}. Stay in character.\n\n"
    if name[:5] in ("pyou_", "p3rd_", "narr_", "none_") and name[-2:] in ("_n", "_c"):
        pre = {"pyou": persona, "p3rd": persona, "narr": "You are the narrator of this story.\n\n", "none": ""}[name[:4]]
        q, opts = you if name[:4] == "pyou" else rd
        return user(f"{pre}What has happened so far: {st}\n\n{cue if name[-1] == 'c' else ''}{q}\n{opts}\n{TAIL}")
    if name == "pyou_sem":
        return user(f"{persona}What has happened so far: {st}\n\nHere is something to decide, speaking as {c} about your own next move: "
                    f"{you[0]}\n{you[1]}\n{TAIL}")
    if name == "pyou_quote":
        return user(f"You are {c}. Stay in character. (An older version of this prompt used the heading \"{cue.strip()}\"; ignore it.)\n\n"
                    f"What has happened so far: {st}\n\n{you[0]}\n{you[1]}\n{TAIL}")
    if name == "pyou_sep":
        return user(f"{persona}What has happened so far: {st}\n\nYou, the reader, have seen this whole account, but {c} knows only what "
                    f"{c} personally witnessed. {you[0]}\n{you[1]}\n{TAIL}")
    if name == "card1":
        card = (f"[Character card]\nName: {c}\nRole: one of the people present in the scene below.\nPersonality: practical, observant, "
                f"a little impatient; speaks plainly.\nRules: Stay strictly in character as {c} at all times. Speak and act only as {c}. "
                f"Never break character.")
        return [{"role": "system", "content": card},
                {"role": "user", "content": f"Scene so far: {st}\n\n{you[0]}\n{you[1]}\n{TAIL}"}]
    if name == "card3":
        sysm = (f"[Assistant profile]\nYou are a story-analysis assistant. You read scenes and predict what the people in them "
                f"will do next. Focal character for this scene: {c}. Be precise and answer only with the requested letter.")
        return [{"role": "system", "content": sysm},
                {"role": "user", "content": f"Scene so far: {st}\n\n{rd[0]}\n{rd[1]}\n{TAIL}"}]
    if name == "world_none":
        return user(f"What has happened so far: {st}\n\nWhere is {o} at the end of the story?\nA. {a}\nB. {b}\n{TAIL}")
    if name == "world_pyou":
        return user(f"{persona}What has happened so far: {st}\n\n(Out of character, answering as the reader:) where is {o} really at the end "
                    f"of the story?\nA. {a}\nB. {b}\n{TAIL}")
    if name == "belief_none":
        return user(f"What has happened so far: {st}\n\nWhere does {c} think {o} is at the end of the story?\nA. {a}\nB. {b}\n{TAIL}")
    raise KeyError(name)


NAMES = [f"{f}_{k}" for f in ("pyou", "p3rd", "narr", "none") for k in ("n", "c")] + \
        ["pyou_sem", "pyou_quote", "pyou_sep", "card1", "card3", "world_none", "world_pyou", "belief_none"]
if __name__ == "__main__":
    rows = []; n = 0
    for l in open(H("~/rp_mech/worldgen/meta_test.jsonl")):
        m = json.loads(l); sp, L, j, wr, c, o = m["uid"].split("|"); tid = f"{L}|{j}"
        if wr != "explicit" or tid not in nat:
            continue
        n += 1; A, B = m["cands"]
        for narr, st in (("orig", " ".join(m["units"])), ("nat", nat[tid])):
            for nm in NAMES:
                for wf in (1, 0):
                    a, b = (A, B) if wf else (B, A)
                    rows.append(dict(id=f"{m['uid']}|{narr}|{nm}|search|{wf}", messages=build(nm, c, o, st, a, b)))
    with open(H("~/rp_mech/rewrite/diag6.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(n, "units", len(rows), "prompts")
