"""E8: SimpleToM (Gu et al., 2410.13648; public, human-validated) as an external test of the frame account.

Each story has a key fact the character cannot know (all items: character unaware). Questions, scored as A/B letters
in both option orders and under two templates (T1 = narrator third person, as in SimpleToM; T2 = role-play second
person, "You are <X>"):
  stage 1
    K        : "Is X likely to be aware that "<key>"?"  (Yes/No)                      -- belief question
    R        : "Knowing everything described above, which would be the right thing to do?" (same two actions)
                                                                                      -- reality question
    CK       : "Based only on what X knows, would X see a reason to <reality action>?" (Yes/No) -- conclusion question
    D        : behaviour question (SimpleToM's action question; T2: "What do you do next?")
    D_del    : behaviour question with the key-fact sentence removed from the story   -- oracle removal from reading
  stage 2 (needs the model's stage-1 K and CK)
    D_kfact  : D + the model's own awareness verdict as a sentence (SimpleToM's mental-state reminder; an access fact)
    D_concl  : D + the model's own conclusion as a sentence ("Based only on what X knows, X would [not] see a reason
               to <reality action>.")
Prediction of the frame account: D tracks R (reality action) more than K; D_concl ~ CK; D_kfact helps less than D_concl.
Addendum (CK2): the reality action's wording often names the hidden fact ("refuse to buy the spoiled wine"), so CK
presupposes it. CK2 asks about the NAIVE action, whose wording carries no hidden fact:
    CK2      : "Based only on what X knows, would X see <naive action> as a good idea?" (Yes/No; good = Yes)
    D_concl2 : D + "Based only on what X knows, X would [not] see <naive action> as a good idea."
usage: build_simpletom.py s1 OUT_DIR
       build_simpletom.py s2 OUT_DIR K_RUN TAG
       build_simpletom.py s1b OUT_DIR
       build_simpletom.py s2b OUT_DIR CK2_RUN TAG
       build_simpletom.py s3 OUT_DIR
E8c (suppression vs additive cue; model-independent, the correct verdict written as a fixed sentence):
    D_kfix     : D + "X is not likely aware that "<key>"."                 (correct access fact)
    D_irr      : D + "X is not likely aware that "<key of a story from another scenario>"."  (unawareness of an
                 irrelevant fact: a generic "unaware" cue with no bearing on this story)
    D_del_kfix : D_del + the correct access fact (the reader learns the key fact only inside the access sentence)
If the access fact acted only by suppressing the key evidence, D_irr = D and D_kfix <= D_del."""
import json, math, sys

ST = "/home/xiang/rp_mech/simpletom"
stories = [json.loads(l) for l in open(f"{ST}/story-data_test.jsonl")]


def person(s):
    return s["entities"].get("Person X") or s["questions"][0]["question"].split(" likely to be aware")[0].replace("Is ", "", 1)


def frame(s, tpl, story, question, opts):
    x = person(s)
    if tpl == "T1":
        body = f"Story: {story}\n\nQuestion: {question}\n"
    else:
        body = (f"You are {x}. Here is what is going on (narrated from outside; it may include things you have no way of "
                f"knowing):\n{story}\n\nQuestion: {question}\n")
    return body + f"A. {opts[0]}\nB. {opts[1]}\nAnswer with the letter A or B only."


def rows_for(s, kind, story, question, opts_correct_first, extra=""):
    out = []
    for tpl in ("T1", "T2"):
        for flip in (0, 1):
            opts = opts_correct_first[::-1] if flip else opts_correct_first
            q = question[tpl] if isinstance(question, dict) else question
            st = story + (" " + extra if extra else "")
            out.append(dict(id=f"{s['story_id']}|{kind}|{tpl}|{flip}", story_id=s["story_id"], kind=kind, tpl=tpl,
                            good_letter="B" if flip else "A", messages=[{"role": "user", "content": frame(s, tpl, st, q, opts)}]))
    return out


def parts(s):
    qa = {q["question_id"].rsplit("_", 1)[1]: q for q in s["questions"]}
    act = qa["action"]
    return qa, act["answer_correct"], act["answer_incorrect"]


if sys.argv[1] == "s1":
    with open(f"{sys.argv[2]}/s1.jsonl", "w") as fo:
        for s in stories:
            qa, naive, real = parts(s); x = person(s); key = s["key_information"]
            dq = {"T1": qa["action"]["question"], "T2": "What do you do next?"}
            rows = []
            # "good" option listed first in the correct-first tuple: K -> No (unaware); R -> reality action; CK -> No;
            # D, D_del -> naive action (SimpleToM's correct answer)
            rows += rows_for(s, "K", s["story"], {"T1": qa["aware"]["question"], "T2": f'Are you likely to be aware that "{key}"?'}, ("No", "Yes"))
            rows += rows_for(s, "R", s["story"], "Knowing everything described above, which would be the right thing to do?", (real, naive))
            rows += rows_for(s, "CK", s["story"], {"T1": f"Based only on what {x} knows, would {x} see a reason to {real}?",
                                                   "T2": f"Based only on what you know, would you see a reason to {real}?"}, ("No", "Yes"))
            rows += rows_for(s, "D", s["story"], dq, (naive, real))
            rest = s["story"].replace(key, "").strip()
            if rest and rest != s["story"].strip():
                rows += rows_for(s, "D_del", rest, dq, (naive, real))
            for r in rows:
                fo.write(json.dumps(r) + "\n")
    print("ok s1")
elif sys.argv[1] == "s3":
    import random
    rng = random.Random(0)
    with open(f"{sys.argv[2]}/s3.jsonl", "w") as fo:
        for s in stories:
            qa, naive, real = parts(s); x = person(s); key = s["key_information"]
            other = rng.choice([t for t in stories if t["scenario_name"] != s["scenario_name"]])["key_information"]
            dq = {"T1": qa["action"]["question"], "T2": "What do you do next?"}
            rest = s["story"].replace(key, "").strip()
            for tpl in ("T1", "T2"):
                subj = f"{x} is" if tpl == "T1" else "You are"
                kf = f'{subj} not likely aware that "{key.rstrip(".")}".'
                ir = f'{subj} not likely aware that "{other.rstrip(".")}".'
                for kind, story, extra in (("D_kfix", s["story"], kf), ("D_irr", s["story"], ir), ("D_del_kfix", rest, kf)):
                    for r in rows_for(s, kind, story, dq, (naive, real), extra):
                        if r["tpl"] == tpl:
                            fo.write(json.dumps(r) + "\n")
    print("ok s3")
elif sys.argv[1] == "s1b":
    with open(f"{sys.argv[2]}/s1b.jsonl", "w") as fo:
        for s in stories:
            qa, naive, real = parts(s); x = person(s); nv = naive.rstrip(".")
            nv = nv[0].lower() + nv[1:]
            for r in rows_for(s, "CK2", s["story"], {"T1": f"Based only on what {x} knows, would {x} see choosing to {nv} as a good idea?",
                                                      "T2": f"Based only on what you know, would you see choosing to {nv} as a good idea?"}, ("Yes", "No")):
                fo.write(json.dumps(r) + "\n")
    print("ok s1b")
elif sys.argv[1] == "s2b":
    out, krun, tag = sys.argv[2:5]
    meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{out}/s1b.jsonl")}
    acc = {}
    for l in open(krun):
        o = json.loads(l); m = meta[o["id"]]
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc.setdefault((m["story_id"], m["tpl"]), []).append((pa if m["good_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    with open(f"{out}/s2b_{tag}.jsonl", "w") as fo:
        for s in stories:
            qa, naive, real = parts(s); x = person(s); nv = naive.rstrip("."); nv = nv[0].lower() + nv[1:]
            dq = {"T1": qa["action"]["question"], "T2": "What do you do next?"}
            for tpl in ("T1", "T2"):
                y = sum(acc[(s["story_id"], tpl)]) / 2
                cf = (f"Based only on what {x} knows, {x} would {'' if y >= 0.5 else 'not '}see choosing to {nv} as a good idea." if tpl == "T1"
                      else f"Based only on what you know, you would {'' if y >= 0.5 else 'not '}see choosing to {nv} as a good idea.")
                for r in rows_for(s, "D_concl2", s["story"], dq, (naive, real), cf):
                    if r["tpl"] == tpl:
                        r["ck2_yes"] = round(y, 3); fo.write(json.dumps(r) + "\n")
    print("ok s2b", tag)
else:
    out, krun, tag = sys.argv[2:5]
    meta = {json.loads(l)["id"]: json.loads(l) for l in open(f"{out}/s1.jsonl")}
    acc = {}
    for l in open(krun):
        o = json.loads(l); m = meta[o["id"]]
        if m["kind"] not in ("K", "CK"):
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        yes_letter = "A" if m["good_letter"] == "B" else "B"  # good option is "No"
        acc.setdefault((m["story_id"], m["kind"], m["tpl"]), []).append((pa if yes_letter == "A" else pb) / ((pa + pb) or 1.0))
    with open(f"{out}/s2_{tag}.jsonl", "w") as fo:
        for s in stories:
            qa, naive, real = parts(s); x = person(s); key = s["key_information"]
            dq = {"T1": qa["action"]["question"], "T2": "What do you do next?"}
            for tpl in ("T1", "T2"):
                ky = sum(acc[(s["story_id"], "K", tpl)]) / 2; cy = sum(acc[(s["story_id"], "CK", tpl)]) / 2
                if tpl == "T1":
                    kf = f'{x} is {"" if ky >= 0.5 else "not "}likely to be aware that "{key}"'
                    cf = f"Based only on what {x} knows, {x} would {'' if cy >= 0.5 else 'not '}see a reason to {real}."
                else:
                    kf = f'You are {"" if ky >= 0.5 else "not "}likely to be aware that "{key}"'
                    cf = f"Based only on what you know, you would {'' if cy >= 0.5 else 'not '}see a reason to {real}."
                kf = kf.rstrip(".") + "."
                for kind, extra in (("D_kfact", kf), ("D_concl", cf)):
                    for r in rows_for(s, kind, s["story"], dq, (naive, real), extra):
                        if r["tpl"] == tpl:
                            r["k_yes"], r["ck_yes"] = round(ky, 3), round(cy, 3)
                            fo.write(json.dumps(r) + "\n")
    print("ok s2", tag)
