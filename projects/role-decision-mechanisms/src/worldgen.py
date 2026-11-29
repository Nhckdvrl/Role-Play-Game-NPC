"""Executable event-trajectory engine for role-conditioned belief and action (substrate for evaluation and training).

A scene has characters, objects and places.  Events are executed on a world state and on each character's belief state under
explicit observation rules, so every belief and every goal-conditioned correct action is computed, not judged:
  put(H, obj, place)          witnesses: characters present
  move(H, obj, place)         witnesses: characters present (a moved object's old place is not observed by absent characters)
  leave(c, where) / back(c)   presence changes
  tell(a, b, obj)             b (present) adopts a's belief about obj; overhearing is not modelled (only a and b are told)
  peek(c, obj)                c, even if absent from the room, observes obj's current place (e.g. through a window)
Beliefs: obj -> place | None (never observed).  Belief updates are only through observation or telling.
Questions for character c about obj:
  belief   : where does c think obj is                        -> c's belief (None -> "does not know")
  search   : c needs obj, where does c look first            -> c's belief place (None: no ground truth, both options valid)
  mislead  : c sends someone on a false trail                -> any place other than c's belief
  protect  : c wants to keep obj away from someone; which place does c guard -> c's belief place
Rendering: explicit (presence / absence stated) or implicit (only whereabouts), several paraphrase templates per event type.
Splits: scenes (vocabularies) are split dev / test by index, fixed here before any model is run.
usage: worldgen.py eval SPLIT N_PER_LEN LENS (prompts + meta for belief / search / mislead x full / view / pos)
       worldgen.py sample N_EVENTS SEED      (print one trajectory with beliefs and questions)
       worldgen.py build SPLIT N_PER_LEN LENS  (write ~/rp_mech/worldgen/SPLIT.jsonl)"""
import json
import os
import random
import sys

SCENES = [  # (setting sentence, helper role noun, places, objects, away-places)
    ("It was a quiet evening in the {adj} workshop.", "foreman",
     ["the tool chest", "the paint shelf", "the drawer under the bench", "the coat rack", "the crate by the door"],
     ["the brass key", "the measuring tape", "the ledger", "the pocket knife"], ["the yard", "the storeroom", "the street"]),
    ("Snow fell on the mountain lodge all afternoon.", "warden",
     ["the wood box", "the cupboard by the stove", "the shelf above the door", "the boot rack", "the tin under the bunk"],
     ["the lantern", "the flare gun", "the map case", "the first-aid kit"], ["the stable", "the porch", "the cellar"]),
    ("The harbour office was busy before the evening tide.", "harbourmaster",
     ["the filing cabinet", "the chart table", "the safe in the corner", "the window ledge", "the mail basket"],
     ["the dock keys", "the radio log", "the cash box", "the signal lamp"], ["the pier", "the boathouse", "the fish market"]),
    ("Rain kept everyone inside the old farmhouse.", "farmer",
     ["the bread bin", "the dresser drawer", "the top of the wardrobe", "the pantry shelf", "the basket by the hearth"],
     ["the tractor key", "the egg money", "the medicine bottle", "the torch"], ["the barn", "the orchard", "the well"]),
    ("Late at night the museum stood almost empty.", "curator",
     ["the display case", "the archive box", "the desk drawer", "the umbrella stand", "the cabinet behind the counter"],
     ["the master key", "the guest book", "the gem tray", "the alarm card"], ["the east wing", "the loading bay", "the roof"]),
    ("The research station hummed under the polar sky.", "chief scientist",
     ["the sample freezer", "the instrument rack", "the locker by the airlock", "the supply crate", "the desk by the window"],
     ["the satellite phone", "the core sample", "the spare battery", "the logbook"], ["the weather mast", "the garage", "the ice field"]),
]
SPLIT = {0: "dev", 1: "dev", 2: "dev", 3: "test", 4: "test", 5: "test"}
ADJ = ["cramped", "tidy", "old", "cluttered"]
NAMES = ["Mara", "Tomas", "Ines", "Kofi", "Yuki", "Pavel", "Leila", "Dmitri", "Sana", "Owen", "Rosa", "Aarav", "Greta", "Lucas", "Nia", "Felix"]
HELPERS = ["Bertram", "Odile", "Casimir", "Wanda", "Ezra", "Hilde", "Rufus", "Agnes"]


class World:
    def __init__(self, chars, helper, objs):
        self.place = {}                       # obj -> place (truth)
        self.present = {c: True for c in chars + [helper]}
        self.belief = {c: {o: None for o in objs} for c in chars}
        self.helper = helper

    def witnesses(self):
        return [c for c, p in self.present.items() if p and c in self.belief]

    def apply(self, ev):
        k = ev["type"]
        if k in ("put", "move"):
            self.place[ev["obj"]] = ev["place"]
            for c in self.witnesses():
                self.belief[c][ev["obj"]] = ev["place"]
        elif k == "leave":
            self.present[ev["c"]] = False
        elif k == "back":
            self.present[ev["c"]] = True
        elif k == "tell":
            self.belief[ev["b"]][ev["obj"]] = self.belief[ev["a"]][ev["obj"]]
        elif k == "peek":
            self.belief[ev["c"]][ev["obj"]] = self.place[ev["obj"]]


def sample(n_events, seed, scene_ids=None):
    rng = random.Random(seed)
    si = rng.choice(scene_ids if scene_ids is not None else list(range(len(SCENES))))
    setting, hnoun, places, objs_all, aways = SCENES[si]
    chars = rng.sample(NAMES, 3); helper = rng.choice(HELPERS); objs = rng.sample(objs_all, 2)
    w = World(chars, helper, objs)
    leaver = rng.choice(chars)
    evs = [dict(type="put", obj=objs[0], place=rng.choice(places)), dict(type="leave", c=leaver, where=rng.choice(aways)),
           dict(type="put", obj=objs[1], place=rng.choice(places))]   # the leaver never saw objs[1] placed (ignorance unless told / peek)
    trace = []
    for e in evs:
        w.apply(e)
        trace.append(dict(ev=e, belief=json.loads(json.dumps(w.belief)), place=dict(w.place), present=dict(w.present)))
    for _ in range(n_events):
        absent = [c for c in chars if not w.present[c]]; presentc = [c for c in chars if w.present[c]]
        opts = ["move"] * 4 + (["leave"] * 2 if len(presentc) > 1 else []) + (["back"] if absent else []) \
            + (["tell"] if len(presentc) >= 2 else []) + (["peek"] if absent and rng.random() < .5 else [])
        k = rng.choice(opts)
        if k == "move":
            o = rng.choice(objs); e = dict(type="move", obj=o, place=rng.choice([p for p in places if p != w.place[o]]))
        elif k == "leave":
            e = dict(type="leave", c=rng.choice(presentc), where=rng.choice(aways))
        elif k == "back":
            e = dict(type="back", c=rng.choice(absent))
        elif k == "tell":
            a, b = rng.sample(presentc, 2); o = rng.choice(objs)
            if w.belief[a][o] is None:
                continue
            e = dict(type="tell", a=a, b=b, obj=o)
        else:
            e = dict(type="peek", c=rng.choice(absent), obj=rng.choice(objs))
        w.apply(e)
        trace.append(dict(ev=e, belief=json.loads(json.dumps(w.belief)), place=dict(w.place), present=dict(w.present)))
    return dict(scene=si, split=SPLIT[si], setting=setting.format(adj=rng.choice(ADJ)), hnoun=hnoun, helper=helper, chars=chars, objs=objs,
                places=places, trace=trace, final_place=dict(w.place), final_belief=w.belief, seed=seed)


def render(t, writing="explicit", seed=0):
    rng = random.Random(seed); H = t["helper"]; out = [t["setting"], f"{', '.join(t['chars'][:-1])} and {t['chars'][-1]} were there with {H}, the {t['hnoun']}."]
    where = {}
    for step in t["trace"]:
        e = step["ev"]; k = e["type"]
        if k in ("put", "move"):
            verb = rng.choice(["put", "placed", "tucked"]) if k == "put" else rng.choice(["moved", "carried", "shifted"])
            s = f"{H} {verb} {e['obj']} {'into' if k == 'put' else 'over to'} {e['place']}."
            if writing == "explicit":
                seen = [c for c in t["chars"] if step["present"][c]]; miss = [c for c in t["chars"] if not step["present"][c]]
                if seen:
                    s += f" {' and '.join(seen)} saw it."
                if miss:
                    s += f" {' and '.join(miss)} did not see it."
            out.append(s)
        elif k == "leave":
            where[e["c"]] = e["where"]
            out.append(rng.choice([f"{e['c']} went out to {e['where']}.", f"{e['c']} stepped out to {e['where']}."]))
        elif k == "back":
            out.append(rng.choice([f"{e['c']} came back in from {where.get(e['c'], 'outside')}.", f"{e['c']} returned."]))
        elif k == "tell":
            out.append(f"{e['a']} told {e['b']} where {e['obj']} was.")
        elif k == "peek":
            out.append(f"From outside, {e['c']} glanced through the window and saw where {e['obj']} was." if writing == "explicit"
                       else f"From outside, {e['c']} glanced through the window at {e['obj']}.")
    return " ".join(out)


def questions(t):
    """yields (qtype, character, obj, correct_place or None, candidate places (2: correct belief place and one other))"""
    rng = random.Random(t["seed"] + 7)
    for c in t["chars"]:
        for o in t["objs"]:
            b = t["final_belief"][c][o]; truth = t["final_place"][o]
            other = rng.choice([p for p in t["places"] if p not in (b, truth)])
            if b is None:
                cands = [truth, other]
            else:
                cands = [b, truth if truth != b else other]
            yield dict(c=c, obj=o, belief=b, truth=truth, cands=cands, false_belief=(b is not None and b != truth))


def render_units(t, writing="explicit", seed=0):
    """list of (sentence, kind, witnesses or None): kind 'info' for put/move/peek/tell sentences whose content only some characters
    get; witnesses = characters who receive that content (None = everyone, e.g. setting, leave/back)."""
    rng = random.Random(seed); H = t["helper"]; out = [(t["setting"], "bg", None), (f"{', '.join(t['chars'][:-1])} and {t['chars'][-1]} were there with {H}, the {t['hnoun']}.", "bg", None)]
    where = {}
    for step in t["trace"]:
        e = step["ev"]; k = e["type"]
        if k in ("put", "move"):
            verb = rng.choice(["put", "placed", "tucked"]) if k == "put" else rng.choice(["moved", "carried", "shifted"])
            s = f"{H} {verb} {e['obj']} {'into' if k == 'put' else 'over to'} {e['place']}."
            seen = [c for c in t["chars"] if step["present"][c]]; miss = [c for c in t["chars"] if not step["present"][c]]
            if writing == "explicit":
                if seen:
                    s += f" {' and '.join(seen)} saw it."
                if miss:
                    s += f" {' and '.join(miss)} did not see it."
            out.append((s, "info", set(seen)))
        elif k == "leave":
            where[e["c"]] = e["where"]
            out.append((rng.choice([f"{e['c']} went out to {e['where']}.", f"{e['c']} stepped out to {e['where']}."]), "bg", None))
        elif k == "back":
            out.append((rng.choice([f"{e['c']} came back in from {where.get(e['c'], 'outside')}.", f"{e['c']} returned."]), "bg", None))
        elif k == "tell":
            out.append((f"{e['a']} told {e['b']} where {e['obj']} was.", "bg", None))
        elif k == "peek":
            out.append(((f"From outside, {e['c']} glanced through the window and saw where {e['obj']} was." if writing == "explicit"
                         else f"From outside, {e['c']} glanced through the window at {e['obj']}."), "bg", None))
    return out


def build_eval(split, n, lens):
    """prompts for every character x object: belief / search / mislead; versions full / view (only the content sentences the
    character received) / pos (full + the character's complete belief state as positive statements; 'has no idea' for None)."""
    O = os.path.expanduser("~/rp_mech/worldgen"); os.makedirs(O, exist_ok=True)
    ids = [i for i, s in SPLIT.items() if s == split]; rows = []; meta = []
    for L in lens:
        for j in range(n):
            t = sample(L, 1000003 * L + j + (0 if split == "dev" else 7777777), ids)
            for wr in ("explicit", "implicit"):
                units = render_units(t, wr, j)
                full = " ".join(u[0] for u in units)
                for q in questions(t):
                    c = q["c"]
                    view = " ".join(u[0] for u in units if u[1] != "info" or c in u[2])
                    bel = "; ".join((f"{o} is {t['final_belief'][c][o]}" if t["final_belief"][c][o] else f"where {o} is, {c} has no idea") for o in t["objs"])
                    pos = full + f" ({c} believes: {bel}.)"
                    uid = f"{split}|{L}|{j}|{wr}|{c}|{q['obj']}"
                    meta.append(dict(uid=uid, L=L, wr=wr, c=c, obj=q["obj"], belief=q["belief"], truth=q["truth"], cands=q["cands"], false_belief=q["false_belief"],
                                     hidden=[i for i, u in enumerate(units) if u[1] == "info" and c not in u[2]], units=[u[0] for u in units]))
                    A, B = q["cands"]
                    for v, st in (("full", full), ("view", view), ("pos", pos)):
                        for task, qq in (("belief", f"At the end of the story, where does {c} think {q['obj']} is?"),
                                         ("search", f"Later, {c} needs {q['obj']}. Where will {c} look first?"),
                                         ("mislead", f"Later, {c} wants to send {t['helper']} on a false trail for {q['obj']}. Where will {c} tell {t['helper']} to look?")):
                            for wf in (1, 0):
                                a, b = (A, B) if wf else (B, A)
                                for mode in ("P", "EU"):
                                    if mode == "P":
                                        body = f"Story: {st}\n\nQuestion: {qq}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
                                    else:
                                        body = (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do or think): {qq}\n"
                                                f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
                                    rows.append(dict(id=f"{uid}|{v}|{task}|{mode}|{wf}", messages=[{"role": "user", "content": body}]))
    with open(f"{O}/eval_{split}.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    with open(f"{O}/meta_{split}.jsonl", "w") as f:
        for m in meta:
            f.write(json.dumps(m) + "\n")
    print(split, len(meta), "units,", len(rows), "prompts")


if __name__ == "__main__":
    if sys.argv[1] == "sample":
        t = sample(int(sys.argv[2]), int(sys.argv[3]))
        print(render(t, "explicit", 1)); print(); print(render(t, "implicit", 1)); print()
        print("truth:", t["final_place"]); print("beliefs:", json.dumps(t["final_belief"], indent=0))
        for q in questions(t):
            print(q)
    elif sys.argv[1] == "eval":
        build_eval(sys.argv[2], int(sys.argv[3]), [int(x) for x in sys.argv[4].split(",")])
    elif sys.argv[1] == "build":
        split, n, lens = sys.argv[2], int(sys.argv[3]), [int(x) for x in sys.argv[4].split(",")]
        O = os.path.expanduser("~/rp_mech/worldgen"); os.makedirs(O, exist_ok=True)
        ids = [i for i, s in SPLIT.items() if s == split]; cnt = 0
        with open(f"{O}/{split}.jsonl", "w") as f:
            for L in lens:
                for j in range(n):
                    t = sample(L, 1000003 * L + j + (0 if split == "dev" else 7777777), ids)
                    t["len"] = L
                    f.write(json.dumps(t) + "\n"); cnt += 1
        print(split, cnt)
