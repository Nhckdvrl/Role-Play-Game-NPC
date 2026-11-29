"""Access-counterfactual pairs for the MV train / dev splits (EXPERIMENTS_LOG M4): for a probe's character and event,
a minimally edited story in which only the character's access flips (absent / adverbial -> present, topic_only ->
overheard, present / overheard -> absent_stated).  Edits written by Sonnet 5.5 agents (spec ~/rp_mech/mv/flip/flip_prompt.md).

stages
  merge   : flip/out/*.jsonl -> flip/flips.jsonl (validated: known sids, non-empty edits that differ from the original);
            each record: story, pid, split, character, eid, orig_route, target_route, correct ("with"/"without"),
            segments (edited, with original carries), and the character's clean view of the edited story
  prompts : dev flips -> ~/rp_mech/method/dev/flip.jsonl, decision prompts in the method_mv.py format
            (ver = flipfull / flipview), so `method_mv.py analyze` and method_cpsd.py score can read them
  analyze NAME [NAME ...] : access selectivity on dev pairs (original vs flipped story, same probe): S = P(know | version the
            character knows) - P(know | version they do not know); base, gold-view oracle and each method (NAME = base or a CPSD run
            name; reads runs/hfbase_TAG / cpsd_NAME_TAG for the originals and runs/flipeval_* for the flipped stories; TAG env, default qwen3_8b)
usage: build_flip.py merge|prompts|analyze"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_mv import KNOW, NOKNOW  # noqa: E402

MV = os.path.expanduser("~/rp_mech/mv")
F = f"{MV}/flip"


def stories():
    sp = json.load(open(f"{MV}/mv_split.json"))["stories"]
    return {s["id"]: (s, sp[s["id"]]) for s in (json.loads(l) for l in open(f"{MV}/mv_clean.jsonl"))}


def view_of(segs, events, c, route_override):
    unk = {e["eid"] for e in events if route_override.get(e["eid"], e["access"][c]["route"]) in NOKNOW}
    return " ".join(g["text"] for g in segs if not set(g.get("carries", [])) & unk)


stage = sys.argv[1]
if stage == "merge":
    S = stories(); out = []; why = {}
    for f in sorted(glob.glob(f"{F}/out/*.jsonl")):
        for l in open(f):
            l = l.strip()
            if not l:
                continue
            try:
                o = json.loads(l)
            except json.JSONDecodeError:
                why["bad json"] = why.get("bad json", 0) + 1; continue
            if o.get("story") not in S:
                why["unknown story"] = why.get("unknown story", 0) + 1; continue
            s, split = S[o["story"]]
            q = next((q for q in s["probes"] if q["pid"] == o.get("pid")), None)
            if q is None:
                why["unknown probe"] = why.get("unknown probe", 0) + 1; continue
            edits = {int(k): v for k, v in (o.get("edits") or {}).items() if str(k).isdigit()}
            orig = {g["sid"]: g["text"] for g in s["segments"]}
            if not edits:
                why["empty edits"] = why.get("empty edits", 0) + 1; continue
            if any(k not in orig for k in edits) or all(orig[k].strip() == v.strip() for k, v in edits.items()):
                why["bad edits"] = why.get("bad edits", 0) + 1; continue
            ev = {e["eid"]: e for e in s["events"]}; c = q["character"]; e = ev[q["eid"]]
            tr = o.get("target_route"); r0 = e["access"][c]["route"]
            if tr not in KNOW | NOKNOW or (tr in KNOW) == (r0 in KNOW):
                why["route"] = why.get("route", 0) + 1; continue
            segs = [dict(g, text=edits.get(g["sid"], g["text"])) for g in s["segments"]]
            out.append(dict(story=s["id"], pid=q["pid"], split=split, character=c, eid=q["eid"], orig_route=r0, target_route=tr,
                            correct="with" if tr in KNOW else "without", question=q["question"],
                            option_with_knowledge=q["option_with_knowledge"], option_without_knowledge=q["option_without_knowledge"],
                            edited_sids=sorted(edits), full=" ".join(g["text"] for g in segs),
                            view=view_of(segs, s["events"], c, {q["eid"]: tr}), note=o.get("note", "")))
    with open(f"{F}/flips.jsonl", "w") as fo:
        for r in out:
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(out), "flips kept; dropped:", why)
    print("by split / direction:", dict(Counter((r["split"], r["orig_route"] + "->" + r["target_route"]) for r in out)))

elif stage == "prompts":
    def body(mode, c, st, q, a, b):  # same templates as method_mv.body (no instruction)
        if mode == "P":
            return f"Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
        return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\n"
                f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
    n = 0; SPL = os.environ.get("SPLIT", "dev"); os.makedirs(os.path.expanduser(f"~/rp_mech/method/{SPL}"), exist_ok=True)
    with open(os.path.expanduser(f"~/rp_mech/method/{SPL}/flip.jsonl"), "w") as fo:
        for l in open(f"{F}/flips.jsonl"):
            r = json.loads(l)
            if r["split"] != SPL:
                continue
            for v, st in (("flipfull", r["full"]), ("flipview", r["view"])):
                for wf in (1, 0):
                    a, b = (r["option_with_knowledge"], r["option_without_knowledge"]) if wf else (r["option_without_knowledge"], r["option_with_knowledge"])
                    for mode in ("P", "EU"):
                        fo.write(json.dumps(dict(id=f"{r['story']}|{r['pid']}|{v}|{mode}|{wf}", story=r["story"], pid=r["pid"], ver=v, mode=mode,
                                                 route=r["target_route"], correct=r["correct"], pos_letter="A" if wf else "B",
                                                 messages=[{"role": "user", "content": body(mode, r["character"], st, r["question"], a, b)}]),
                                            ensure_ascii=False) + "\n"); n += 1
    print(SPL, "flip prompts", n)

elif stage == "analyze":
    import math
    from collections import defaultdict
    TAG = os.environ.get("TAG", "qwen3_8b"); R = os.path.expanduser("~/rp_mech/method/dev/runs")
    pairs = [json.loads(l) for l in open(f"{F}/flips.jsonl")]; pairs = [r for r in pairs if r["split"] == "dev"]

    def load(path, rename=None):
        acc = defaultdict(list)
        for l in open(path):
            o = json.loads(l); p = o["id"].split("|"); st, pid, v, mode, wf = p
            if rename:
                v = rename.get(v, v)
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
        return {k: sum(x) / len(x) for k, x in acc.items()}
    for name in sys.argv[2:]:
        if name == "base":
            P = load(f"{R}/hfbase_{TAG}.jsonl"); P.update(load(f"{R}/flipeval_base_{TAG}.jsonl"))
        else:
            P = load(f"{R}/cpsd_{name}_{TAG}.jsonl", {f"cpsd_{name}": "full", f"cpsd_{name}_view": "view"}); P.update(load(f"{R}/flipeval_cpsd_{name}_{TAG}.jsonl"))
        out = []
        for mode in ("P", "EU"):
            rows = []
            for r in pairs:
                k0, k1 = (r["story"], r["pid"], "full", mode), (r["story"], r["pid"], "flipfull", mode)
                if k0 in P and k1 in P:
                    kn, un = (k1, k0) if r["correct"] == "with" else (k0, k1)
                    rows.append((P[kn], P[un]))
            pk, pu = sum(a for a, _ in rows) / len(rows), sum(b for _, b in rows) / len(rows)
            out.append(f"{mode}: P(know|knows) {pk:.3f}  P(know|does not) {pu:.3f}  selectivity {pk - pu:+.3f}  (n={len(rows)})")
        print(f"## {name}  " + " | ".join(out))
