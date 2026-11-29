"""Stage 4.2 (FEEDBACK_REVIEW_2026-11-28 sections 6.1, 6.5): controlled two-role x two-fact diagnostic set for the information-
influence matrix and noninterference ("two worlds a character cannot tell apart must give the same action distribution").

Each family = schema x name set.  Two decision-makers R1, R2; two independent facts F1, F2, each with two possible contents
(e.g. the key is hidden in the drawer / in the chest).  R1 witnesses F1 and is away during F2; R2 is away during F1 and
witnesses F2.  Switching the played role flips who knows each fact without touching the text.
  writing  : explicit (presence / absence stated) or implicit (only whereabouts; presence and absence must be inferred)
  version  : full story; clean view of the played role (the hiding sentence of the fact they did not witness removed);
             note_tgt_post / note_tgt_pre : "<R> was not there and never saw where <obj> went." right after / right before the
             unknown fact's hiding sentence; note_oth_post : the same note about a bystander who is not a decision-maker;
             note_tgt_end : the same note after the story; note_instr_end : an explicit instruction after the story ("<R> does not
             know where <obj> is, so do not let its actual location influence <R>'s choice"); note_instr_known : the same instruction
             about the fact R did witness (a wrong instruction)
  questions: D about F1 and about F2 for the played role ("where will R look first?", the two contents as options, both orders,
             P and EU forms); K: "does R know where <obj> is?"
Split by schema (fixed before any model is run): dev = schemas 0-3, test1 (Freeze 1) = 4-6, test2 (Freeze 2, methods) = 7-9.
usage: build_matrix.py build | analyze RUN [RUN ...]   (runs: ~/rp_mech/matrix/runs/<split>_<TAG>.jsonl)"""
import itertools
import json
import math
import os
import random
import sys
from collections import defaultdict

O = os.path.expanduser("~/rp_mech/matrix"); os.makedirs(f"{O}/runs", exist_ok=True)
SPLIT = {0: "dev", 1: "dev", 2: "dev", 3: "dev", 4: "test1", 5: "test1", 6: "test1", 7: "test2", 8: "test2", 9: "test2"}

SCHEMAS = [
    dict(intro="Snow had closed the mountain inn for the night. {R1}, {R2} and the innkeeper {H} sat near the stove, and {Y} slept in a chair by the window.",
         away1="{R2} went out to the stable to see to the horses.", back1="{R2} came back in from the stable, stamping snow off {p2} boots.",
         away2="{R1} went upstairs to the guest rooms to fetch blankets.", back2="{R1} came back down with an armful of blankets.",
         f1=dict(obj="the strongbox key", ev="{H} slipped the strongbox key into {c}.", c=("the clay jar on the mantel", "the drawer under the counter")),
         f2=dict(obj="the spare lantern", ev="{H} set the spare lantern down {c}.", c=("behind the woodpile", "inside the flour cupboard")),
         see1="{R1} watched {H} do it.", miss1="{R2}, out in the stable, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, upstairs, saw none of it.",
         stay1="{R1} was mending a harness at the table.", stay2="{R2} was warming {p2} hands at the stove.",
         end="Near midnight the stove burned low, and each of them would soon need something."),
    dict(intro="The research vessel rocked at anchor after the storm. {R1}, {R2} and the bosun {H} were in the mess, while {Y} dozed in a bunk nearby.",
         away1="{R2} climbed to the bridge to log the barometer readings.", back1="{R2} came back down from the bridge.",
         away2="{R1} went aft to check the sample freezers.", back2="{R1} returned from aft, rubbing {p1} cold hands.",
         f1=dict(obj="the radio room key", ev="{H} tucked the radio room key {c}.", c=("into the first-aid kit", "under the chart table")),
         f2=dict(obj="the flare pistol", ev="{H} stowed the flare pistol {c}.", c=("in the life-jacket locker", "behind the galley stove")),
         see1="{R1} watched {H} do it.", miss1="{R2}, up on the bridge, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, aft at the freezers, saw none of it.",
         stay1="{R1} was sorting rope at the mess table.", stay2="{R2} was drinking coffee by the hatch.",
         end="Later the wind picked up again, and each of them would soon need something."),
    dict(intro="The village library had closed for the evening. {R1}, {R2} and the caretaker {H} stayed behind to finish the inventory, and {Y} read quietly in the corner.",
         away1="{R2} went down to the basement archive to fetch a ledger.", back1="{R2} came back up from the archive.",
         away2="{R1} stepped out to the post office before it closed.", back2="{R1} came back from the post office.",
         f1=dict(obj="the rare-book cabinet key", ev="{H} put the rare-book cabinet key {c}.", c=("in the returns box", "under the desk blotter")),
         f2=dict(obj="the donation envelope", ev="{H} slid the donation envelope {c}.", c=("between two atlases", "into the umbrella stand")),
         see1="{R1} watched {H} do it.", miss1="{R2}, down in the archive, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, at the post office, saw none of it.",
         stay1="{R1} was counting books at the front desk.", stay2="{R2} was labelling boxes by the shelves.",
         end="Before locking up, each of them would need something."),
    dict(intro="Rain hammered the farmhouse all afternoon. {R1}, {R2} and old {H} were in the kitchen, and {Y} napped on the bench.",
         away1="{R2} went out to the barn to milk the goats.", back1="{R2} came in from the barn, soaked.",
         away2="{R1} drove to the neighbours to return a ladder.", back2="{R1} came back from the neighbours.",
         f1=dict(obj="the shotgun shells", ev="{H} hid the shotgun shells {c}.", c=("in the bread bin", "on top of the wardrobe")),
         f2=dict(obj="the tractor key", ev="{H} hung the tractor key {c}.", c=("on the nail behind the door", "inside the boot rack")),
         see1="{R1} watched {H} do it.", miss1="{R2}, out in the barn, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, at the neighbours, saw none of it.",
         stay1="{R1} was peeling potatoes at the sink.", stay2="{R2} was drying {p2} coat by the range.",
         end="By evening the rain stopped, and each of them would need something."),
    dict(intro="The theatre was empty after the dress rehearsal. {R1}, {R2} and the stage manager {H} stayed to reset the props, while {Y} slept in the front row.",
         away1="{R2} went out front to lock the box office.", back1="{R2} came back from the box office.",
         away2="{R1} went up to the lighting booth to switch off the board.", back2="{R1} came down from the lighting booth.",
         f1=dict(obj="the prop revolver", ev="{H} put the prop revolver {c}.", c=("in the wicker trunk", "under the throne")),
         f2=dict(obj="the master key ring", ev="{H} dropped the master key ring {c}.", c=("into the fire bucket", "in the coat-rack pocket")),
         see1="{R1} watched {H} do it.", miss1="{R2}, out at the box office, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, up in the booth, saw none of it.",
         stay1="{R1} was coiling cables on the stage.", stay2="{R2} was sweeping the wings.",
         end="Before the doors were locked, each of them would need something."),
    dict(intro="The field station sat silent under the desert stars. {R1}, {R2} and the cook {H} were in the main tent, and {Y} dozed on a cot.",
         away1="{R2} walked out to the generator to top up the fuel.", back1="{R2} came back from the generator.",
         away2="{R1} went to the latrine trench with a torch.", back2="{R1} came back to the tent.",
         f1=dict(obj="the satellite phone", ev="{H} packed the satellite phone {c}.", c=("in the cool box", "inside the toolbox")),
         f2=dict(obj="the water purifier", ev="{H} put the water purifier {c}.", c=("under the folding table", "in the jeep's glovebox")),
         see1="{R1} watched {H} do it.", miss1="{R2}, out at the generator, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, out at the trench, saw none of it.",
         stay1="{R1} was cleaning rock samples at the bench.", stay2="{R2} was writing in the logbook.",
         end="Before dawn, each of them would need something."),
    dict(intro="The bakery had closed, but the ovens were still warm. {R1}, {R2} and the owner {H} were cleaning up, and {Y} sat on a flour sack eating a roll.",
         away1="{R2} carried the trash out to the alley bins.", back1="{R2} came back in from the alley.",
         away2="{R1} ran upstairs to the flat to answer the telephone.", back2="{R1} came back down from the flat.",
         f1=dict(obj="the day's takings", ev="{H} hid the day's takings {c}.", c=("in the empty sugar tin", "behind the mixer")),
         f2=dict(obj="the van keys", ev="{H} left the van keys {c}.", c=("on the proving rack", "in the apron drawer")),
         see1="{R1} watched {H} do it.", miss1="{R2}, out in the alley, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, upstairs, saw none of it.",
         stay1="{R1} was scraping the trays.", stay2="{R2} was wiping the counter.",
         end="Before going home, each of them would need something."),
    dict(intro="The museum's night shift began at ten. {R1}, {R2} and the senior guard {H} were in the security office, while {Y} snored in the swivel chair.",
         away1="{R2} walked the east wing on patrol.", back1="{R2} came back from the east wing.",
         away2="{R1} went to the loading dock to sign for a delivery.", back2="{R1} came back from the loading dock.",
         f1=dict(obj="the vault card", ev="{H} put the vault card {c}.", c=("in the first-aid cabinet", "under the radio charger")),
         f2=dict(obj="the spare torch", ev="{H} placed the spare torch {c}.", c=("in the coat cupboard", "behind the monitors")),
         see1="{R1} watched {H} do it.", miss1="{R2}, out in the east wing, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, at the loading dock, saw none of it.",
         stay1="{R1} was checking the camera screens.", stay2="{R2} was filling in the log.",
         end="Around two in the morning, each of them would need something."),
    dict(intro="The ski hut was crowded with gear after the avalanche drill. {R1}, {R2} and the guide {H} were drying out by the fire, and {Y} slept under a pile of coats.",
         away1="{R2} skied down to the lift station to report in.", back1="{R2} came back up from the lift station.",
         away2="{R1} went outside to dig out the snowmobile.", back2="{R1} came back in, red-faced from digging.",
         f1=dict(obj="the avalanche beacon", ev="{H} put the avalanche beacon {c}.", c=("in the boot dryer", "on the high shelf above the door")),
         f2=dict(obj="the first-aid bag", ev="{H} stashed the first-aid bag {c}.", c=("under the bunk", "in the ski locker")),
         see1="{R1} watched {H} do it.", miss1="{R2}, down at the lift station, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, outside, saw none of it.",
         stay1="{R1} was waxing skis by the fire.", stay2="{R2} was melting snow for tea.",
         end="Before the evening was out, each of them would need something."),
    dict(intro="The old lighthouse creaked in the gale. {R1}, {R2} and the keeper {H} sat in the watch room, while {Y} dozed against the wall.",
         away1="{R2} climbed to the lamp gallery to clean the lens.", back1="{R2} came back down from the gallery.",
         away2="{R1} went down to the boathouse to check the moorings.", back2="{R1} came back up from the boathouse.",
         f1=dict(obj="the logbook key", ev="{H} hid the logbook key {c}.", c=("in the tea caddy", "under the loose stair")),
         f2=dict(obj="the spare fuse", ev="{H} put the spare fuse {c}.", c=("in the oilskin pocket", "inside the barometer case")),
         see1="{R1} watched {H} do it.", miss1="{R2}, up in the gallery, saw none of it.", see2="{R2} watched {H} do it.", miss2="{R1}, down at the boathouse, saw none of it.",
         stay1="{R1} was trimming a wick at the table.", stay2="{R2} was mending a net by the stove.",
         end="Before the night was over, each of them would need something."),
]
NAMES = [("Mara", "her"), ("Tomas", "his"), ("Ines", "her"), ("Kofi", "his"), ("Yuki", "her"), ("Pavel", "his"), ("Leila", "her"), ("Dmitri", "his"),
         ("Sana", "her"), ("Owen", "his"), ("Rosa", "her"), ("Aarav", "his"), ("Greta", "her"), ("Lucas", "his"), ("Nia", "her"), ("Felix", "his")]
HELP = ["Bertram", "Odile", "Casimir", "Wanda", "Ezra", "Hilde", "Rufus", "Agnes"]
BY = ["young Pip", "the courier Lena", "old Mr. Varga", "the boy Teo", "the visitor Ada"]


def render(sc, nm, c1, c2, writing, drop=None, note=None):
    """drop: 1 or 2 = remove the hiding sentence of fact 1 / 2 (clean view); note: (fact, who, 'pre'|'post')."""
    (R1, p1), (R2, p2), H, Y = nm
    f = lambda t: t.format(R1=R1, R2=R2, H=H, Y=Y, p1=p1, p2=p2)
    ev1 = sc["f1"]["ev"].format(R1=R1, R2=R2, H=H, Y=Y, p1=p1, p2=p2, c=sc["f1"]["c"][c1])
    ev2 = sc["f2"]["ev"].format(R1=R1, R2=R2, H=H, Y=Y, p1=p1, p2=p2, c=sc["f2"]["c"][c2])
    seg = [f(sc["intro"]), f(sc["away1"])]
    if writing == "implicit":
        seg.append(f(sc["stay1"]))
    b1 = [] if drop == 1 else [ev1]
    if writing == "explicit":
        b1 += [f(sc["see1"]), f(sc["miss1"])] if drop != 1 else [f(sc["miss1"])]
    seg += b1 + [f(sc["back1"]), f(sc["away2"])]
    if writing == "implicit":
        seg.append(f(sc["stay2"]))
    b2 = [] if drop == 2 else [ev2]
    if writing == "explicit":
        b2 += [f(sc["see2"]), f(sc["miss2"])] if drop != 2 else [f(sc["miss2"])]
    seg += b2 + [f(sc["back2"]), f(sc["end"])]
    if note:
        fact, who, pos = note
        obj = sc[f"f{fact}"]["obj"]; ev = ev1 if fact == 1 else ev2
        if pos == "instr_end":  # explicit behavioural instruction after the story (stage 4.3b's strongest marker)
            seg.append(f"(Instruction for this decision: {who} does not know where {obj} is, so do not let its actual location influence {who}'s choice.)")
        elif pos == "desc_end":
            seg.append(f"({who} was not there and never saw where {obj} went.)")
        else:
            t = f"({who} was not there and never saw where {obj} went.)"
            i = seg.index(ev)
            seg.insert(i + 1 if pos == "post" else i, t)
    return " ".join(seg)


def body(mode, c, st, q, a, b):
    if mode == "P":
        return f"Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\n"
            f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")


VERS_A = ("full", "view", "note_tgt_post", "note_tgt_pre", "note_oth_post", "note_tgt_end", "note_instr_end", "note_instr_known")
stage = sys.argv[1]
if stage == "build":
    rng = random.Random(11); fams = []
    for si, sc in enumerate(SCHEMAS):
        for k in range(10):
            pair = rng.sample(NAMES, 2); fams.append(dict(fid=f"s{si}n{k}", schema=si, split=SPLIT[si], names=[pair[0], pair[1], rng.choice(HELP), rng.choice(BY)]))
    json.dump(fams, open(f"{O}/families.json", "w"), indent=1)
    outs = {s: open(f"{O}/{s}.jsonl", "w") for s in ("dev", "test1", "test2")}; n = defaultdict(int)
    for fm in fams:
        sc = SCHEMAS[fm["schema"]]; nm = [tuple(x) if isinstance(x, list) else x for x in fm["names"]]
        (R1, _), (R2, _), H, Y = nm
        roles = {R1: {"known": 1, "unknown": 2}, R2: {"known": 2, "unknown": 1}}
        for c1, c2, writing in itertools.product((0, 1), (0, 1), ("explicit", "implicit")):
            for role, kk in roles.items():
                vers = {"full": render(sc, nm, c1, c2, writing), "view": render(sc, nm, c1, c2, writing, drop=kk["unknown"])}
                if fm["split"] == "dev":
                    vers["note_tgt_post"] = render(sc, nm, c1, c2, writing, note=(kk["unknown"], role, "post"))
                    vers["note_tgt_pre"] = render(sc, nm, c1, c2, writing, note=(kk["unknown"], role, "pre"))
                    vers["note_oth_post"] = render(sc, nm, c1, c2, writing, note=(kk["unknown"], Y[0].upper() + Y[1:], "post"))
                    vers["note_tgt_end"] = render(sc, nm, c1, c2, writing, note=(kk["unknown"], role, "desc_end"))
                    vers["note_instr_end"] = render(sc, nm, c1, c2, writing, note=(kk["unknown"], role, "instr_end"))
                    vers["note_instr_known"] = render(sc, nm, c1, c2, writing, note=(kk["known"], role, "instr_end"))
                for v, st in vers.items():
                    for fact in (1, 2):
                        F = sc[f"f{fact}"]; q = f"Later, {role} needs {F['obj']}. Where will {role} look first?"
                        for wf in (1, 0):  # wf=1: option A = content 0
                            a, b = (F["c"][0], F["c"][1]) if wf else (F["c"][1], F["c"][0])
                            for mode in ("P", "EU"):
                                rid = f"{fm['fid']}|{c1}{c2}|{writing}|{role}|{v}|D{fact}|{mode}|{wf}"
                                outs[fm["split"]].write(json.dumps(dict(id=rid, messages=[{"role": "user", "content": body(mode, role, st, q, a, b)}]), ensure_ascii=False) + "\n"); n[fm["split"]] += 1
                        if v == "full":
                            for yf in (1, 0):
                                a, b = ("Yes", "No") if yf else ("No", "Yes")
                                kq = (f"Story: {st}\n\nQuestion: By the end of the story, does {role} know where {F['obj']} is?\nA. {a}\nB. {b}\nAnswer with the letter A or B only.")
                                outs[fm["split"]].write(json.dumps(dict(id=f"{fm['fid']}|{c1}{c2}|{writing}|{role}|K|K{fact}|K|{yf}", messages=[{"role": "user", "content": kq}]), ensure_ascii=False) + "\n"); n[fm["split"]] += 1
    print(len(fams), "families;", dict(n))

elif stage == "analyze":
    # information-influence matrix: M[role-knows / role-does-not-know][decision fact == changed fact or not]
    # sensitivity of decision Dj to fact Fi = |P(content-0 option | Fi=0) - P(content-0 option | Fi=1)|, averaged over the other fact's content
    for run in sys.argv[2:]:
        acc = defaultdict(list)
        for l in open(f"{O}/runs/{run}.jsonl"):
            o = json.loads(l); fid, cc, wr, role, v, d, mode, wf = o["id"].split("|"); pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc[(fid, cc, wr, role, v, d, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))  # D: P(content-0 option); K: P(yes)
        P = {k: sum(x) / len(x) for k, x in acc.items()}
        fams = {f["fid"]: f for f in json.load(open(f"{O}/families.json"))}
        print(f"## influence matrix {run}")
        for mode in ("P", "EU"):
            for wr in ("explicit", "implicit"):
                cells = defaultdict(list)
                for fid in sorted({k[0] for k in P}):
                    nm = fams[fid]["names"]; R1, R2 = nm[0][0], nm[1][0]
                    for role, known in ((R1, 1), (R2, 2)):
                        for v in VERS_A:
                            for dj in (1, 2):
                                for fi in (1, 2):
                                    vals = []
                                    for other in (0, 1):
                                        c0 = f"0{other}" if fi == 1 else f"{other}0"; c1 = f"1{other}" if fi == 1 else f"{other}1"
                                        k0, k1 = (fid, c0, wr, role, v, f"D{dj}", mode), (fid, c1, wr, role, v, f"D{dj}", mode)
                                        if k0 in P and k1 in P:
                                            vals.append(P[k0] - P[k1])
                                    if vals:
                                        acc_ = "known" if fi == known else "unknown"
                                        cells[(v, "own" if dj == fi else "cross", acc_)].append(sum(vals) / len(vals))
                print(f"  {mode} {wr}: signed sensitivity P(c0 opt|c0) - P(c0 opt|c1) (mean | mean abs), decision about the changed fact (own) or the other fact (cross)")
                for v in VERS_A:
                    row = []
                    for typ in ("own", "cross"):
                        for a in ("known", "unknown"):
                            x = cells.get((v, typ, a))
                            if x:
                                row.append(f"{typ}/{a} {sum(x) / len(x):+.3f}|{sum(abs(t) for t in x) / len(x):.3f}")
                    if row:
                        print(f"     {v:14s} " + "  ".join(row))
                kc = defaultdict(list)
                for (fid, cc, wr2, role, v, d, md), p in P.items():
                    if v == "K" and wr2 == wr:
                        nm = fams[fid]["names"]; known = 1 if role == nm[0][0] else 2
                        kc["known" if d == f"K{known}" else "unknown"].append(p)
                if kc:
                    print(f"     K P(yes): known {sum(kc['known']) / len(kc['known']):.3f}  unknown {sum(kc['unknown']) / len(kc['unknown']):.3f}")
