"""E9: does an access fact stop being executed as the context gets longer?  (SimpleToM, same items, only length varies)
Observation (Qwen, items where the model's own K is correct): the access-fact bridge recovers ~0.62 of the removal gap
on SimpleToM (2 sentences), 0.28-0.48 on KNP (~93 words), ~0.26 in real novels (thousands of words).
Here the item is held fixed and neutral filler (scenery / ambient description, no people, no objects from the story) is
inserted
  mid : between the hidden-fact sentence and the story sentence (distance from the fact to the question grows)
  pre : before the story (total length grows, distance from the fact to the question stays the same)
lengths 0 / ~400 / ~1600 words (pre only at 1600); two filler pools (A: weather and landscape, B: town and
building ambience) as paraphrases, alternating over items.
kinds  D       : SimpleToM's behaviour question
       D_kfact : D + a fixed, correct access fact after the story ("<X> is not likely to be aware that "<key>".")
                 (fixed rather than the model's own verdict, so prompts are model-independent; K is 0.93-0.99 correct)
       D_del   : D with the hidden-fact sentence deleted (same filler)
templates T1 (narrator) and T2 ("You are X"), both option orders.
recovery = (P(naive|D_kfact) - P(naive|D)) / (P(naive|D_del) - P(naive|D)) per length.
addon (cue vs filtering, raised by the other session): D_del_kfact = the deleted story + the same access fact.  If the
access fact works as an additive cue ("unaware -> ordinary behaviour"), P(naive|D_del_kfact) > P(naive|D_del); the
leak that survives the bridge is P(naive|D_del_kfact) - P(naive|D_kfact) (both mention the fact once, in the bridge;
only the narration differs), to compare with the plain leak P(naive|D_del) - P(naive|D).
irr (generic-cue control, after the other session's E8c showed an unrelated "X is not likely aware that <fact of an
unrelated story>" moves Qwen's decision as much as the correct fact): D_irr = full story + access fact about the key
fact of a story from a different scenario.  specific recovery = (D_kfact - D_irr) / (D_del - D) per length.
usage: build_simpletom_len.py OUT_DIR [addon|irr]   (writes len.jsonl / len_b.jsonl / len_c.jsonl)
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ST = "/home/xiang/rp_mech/simpletom"
POOL = {
    "A": """The sky was a pale, washed-out blue. A low bank of clouds drifted slowly toward the east. Somewhere far off, the wind
moved through a stand of tall grass. The air smelled faintly of rain that had not yet arrived. Shadows from the clouds slid
across the hills and were gone. A line of telephone poles ran along the distant road. The light shifted from bright to dull
and back again. Leaves on the nearest trees turned their pale undersides up in the breeze. A flock of small birds rose from a
field, circled once, and settled again. The horizon was hazy with the warmth of the day. A thin stream ran beside the road,
low and clear over flat stones. Dry seed heads nodded along the verge. Far away, a church bell rang the hour and stopped. The
fields beyond the fence were striped with the marks of an old harvest. A kite hung motionless high over the valley. The sun
came out from behind a cloud and the colours of the land brightened. A row of poplars leaned slightly in the same direction.
The gravel at the roadside was warm. In the distance a train crossed a bridge, too far away to hear. Dust lifted from a track
and settled. The clouds thickened a little over the ridge. A gate stood open at the edge of a meadow. The grass there was
long and silver-green. A breeze carried the scent of cut hay from somewhere out of sight. A heron stood still at the edge of
a pond. Ripples spread across the water and faded. The afternoon was quiet and ordinary.""",
    "B": """The building's heating ticked softly in the walls. A delivery van idled at the curb across the street and then pulled
away. Fluorescent lights hummed overhead. A radio somewhere played a song at low volume. The floor had been mopped earlier,
and a faint smell of cleaning fluid lingered. Outside, a bus sighed to a stop and its doors folded open. A sign in a shop
window had faded from red to pink. Pigeons walked along the edge of a roof. The clock above the entrance was a few minutes
fast. A shopping trolley rolled a short distance on its own and stopped against a post. Somewhere a door closed. A street
sweeper had passed through in the morning, leaving the gutters damp. The awning of the bakery next door flapped in the wind.
Posters for a concert that had already happened were peeling off a wall. A bicycle was chained to the railings. Traffic
lights changed from green to amber to red with no cars waiting. A vending machine glowed in a corner. The windows were slightly
fogged at the edges. A car alarm went off two streets away and stopped. The pavement had been patched in several places. A
recycling truck worked its way down the block. Somewhere upstairs, a floorboard creaked. The smell of coffee drifted from a
cafe on the corner. A gust of wind carried a paper cup along the street. The afternoon carried on as usual.""",
}


def sentences(pool):
    return [s.strip() + "." for s in " ".join(POOL[pool].split()).split(".") if s.strip()]


def filler(pool, n_words, rng):
    ss = sentences(pool); out = []; w = 0
    while w < n_words:
        rng.shuffle(ss)
        for s in ss:
            out.append(s); w += len(s.split())
            if w >= n_words:
                break
    return " ".join(out)


def person(s):
    return s["entities"].get("Person X") or s["questions"][0]["question"].split(" likely to be aware")[0].replace("Is ", "", 1)


def frame(x, tpl, story, question, opts):
    if tpl == "T1":
        body = f"Story: {story}\n\nQuestion: {question}\n"
    else:
        body = (f"You are {x}. Here is what is going on (narrated from outside; it may include things you have no way of "
                f"knowing):\n{story}\n\nQuestion: {question}\n")
    return body + f"A. {opts[0]}\nB. {opts[1]}\nAnswer with the letter A or B only."


ADDON = False


def main():
    global ADDON
    out = sys.argv[1]
    ADDON = {"addon": True, "irr": "irr"}.get(sys.argv[2], False) if len(sys.argv) > 2 else False
    stories = [json.loads(l) for l in open(f"{ST}/story-data_test.jsonl")]
    n = 0
    # irrelevant-fact control: the key fact of a story from a DIFFERENT scenario, chosen deterministically per story
    irr_key = {}
    for idx, s in enumerate(stories):
        cand = [t for t in stories if t["scenario_name"] != s["scenario_name"]]
        irr_key[s["story_id"]] = random.Random(10_000 + idx).choice(cand)["key_information"].strip()
    name = {"irr": "len_c", True: "len_b", False: "len"}[ADDON]
    with open(f"{out}/{name}.jsonl", "w") as fo:
        for idx, s in enumerate(stories):
            key, sent = s["key_information"].strip(), s["story_sentence"].strip()
            if s["story"].strip() != f"{key} {sent}":
                continue
            qa = {q["question_id"].rsplit("_", 1)[1]: q for q in s["questions"]}
            naive, real = qa["action"]["answer_correct"], qa["action"]["answer_incorrect"]
            x = person(s); pool = "AB"[idx % 2]
            rng = random.Random(idx)
            f400, f1600 = filler(pool, 400, rng), filler(pool, 1600, rng)
            configs = {"L0": ("", ""), "mid400": ("", f400), "mid1600": ("", f1600), "pre1600": (f1600, "")}
            for cfg, (pre, mid) in configs.items():
                full = " ".join(t for t in (pre, key, mid, sent) if t)
                deleted = " ".join(t for t in (pre, mid, sent) if t)
                for tpl in ("T1", "T2"):
                    q = qa["action"]["question"] if tpl == "T1" else "What do you do next?"
                    kf = (f'{x} is not likely to be aware that "{key}"' if tpl == "T1" else f'You are not likely to be aware that "{key}"').rstrip(".") + "."
                    if ADDON == "irr":
                        ik = irr_key[s["story_id"]]
                        kfi = (f'{x} is not likely to be aware that "{ik}"' if tpl == "T1" else f'You are not likely to be aware that "{ik}"').rstrip(".") + "."
                        kinds = (("D_irr", f"{full} {kfi}"),)
                    elif ADDON:
                        kinds = (("D_del_kfact", f"{deleted} {kf}"),)
                    else:
                        kinds = (("D", full), ("D_kfact", f"{full} {kf}"), ("D_del", deleted))
                    for kind, story in kinds:
                        for flip in (0, 1):
                            opts = (real, naive) if flip else (naive, real)
                            fo.write(json.dumps(dict(id=f"{s['story_id']}|{cfg}|{kind}|{tpl}|{flip}", story_id=s["story_id"], cfg=cfg, kind=kind,
                                                     tpl=tpl, pool=pool, good_letter="B" if flip else "A",
                                                     messages=[{"role": "user", "content": frame(x, tpl, story, q, opts)}])) + "\n"); n += 1
    print("ok", n, "prompts")


if __name__ == "__main__":
    main()
