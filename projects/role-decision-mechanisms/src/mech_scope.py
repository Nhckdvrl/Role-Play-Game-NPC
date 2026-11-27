"""Stage 3 cross-scope test (FEEDBACK_REVIEW_2026-11-27.md section 6.4, GPT 4.3): is a qualifier's effect specific to the event it
qualifies (composition with that event) or a generic suppression of anything the story revealed?

Items: MV train + dev characters with probes on two different events a, b (test split untouched).  For each pair the story is
kept and one access note is added for character X about ONE of the two events:
  post_a / post_b : "(X was not there and never heard about this.)" right after the event's source segment  (refers back by "this")
  pre_a  / pre_b  : "X was not there and never heard about this: " prefixed to the event's source segment
  end_a  / end_b  : "(X never heard that <event summary>.)" at the end of the story                         (names the event)
Both probes (about a and about b) are asked under every version.  Specificity = drop on the targeted probe - drop on the other probe.
stages: build [N] -> ~/rp_mech/scope/prompts.jsonl ; analyze TAG [TAG ...] (runs/prompts_TAG.jsonl via method run.sh-style scoring)
usage: mech_scope.py build [N] | analyze TAG ..."""
import json
import math
import os
import random
import sys
from collections import defaultdict

MV = os.path.expanduser("~/rp_mech/mv"); O = os.path.expanduser("~/rp_mech/scope"); os.makedirs(f"{O}/runs", exist_ok=True)


def body(mode, c, st, q, a, b):
    if mode == "P":
        return f"Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\n"
            f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")


stage = sys.argv[1]
if stage == "build":
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    sp = json.load(open(f"{MV}/mv_split.json"))["stories"]; pairs = []
    for s in map(json.loads, open(f"{MV}/mv_clean.jsonl")):
        if sp[s["id"]] == "test":
            continue
        ev = {e["eid"]: e for e in s["events"]}; byc = defaultdict(list)
        for q in s["probes"]:
            byc[q["character"]].append(q)
        for c, qs in byc.items():
            seen = {}
            for q in qs:
                seen.setdefault(q["eid"], q)
            qs = list(seen.values())
            if len(qs) >= 2 and ev[qs[0]["eid"]]["sid"] != ev[qs[1]["eid"]]["sid"]:
                pairs.append((s, c, qs[0], qs[1]))
    random.Random(7).shuffle(pairs); pairs = pairs[:N]; n = 0
    with open(f"{O}/prompts.jsonl", "w") as f:
        for s, c, qa, qb in pairs:
            ev = {e["eid"]: e for e in s["events"]}; segs = [g["text"] for g in s["segments"]]
            idx = {g["sid"]: i for i, g in enumerate(s["segments"])}
            V = {"full": " ".join(segs)}
            for tgt, q in (("a", qa), ("b", qb)):
                e = ev[q["eid"]]; k = idx[e["sid"]]
                V[f"post_{tgt}"] = " ".join(segs[:k + 1] + [f"({c} was not there and never heard about this.)"] + segs[k + 1:])
                V[f"pre_{tgt}"] = " ".join(segs[:k] + [f"{c} was not there and never heard about this: " + segs[k][0].lower() + segs[k][1:]] + segs[k + 1:])
                V[f"end_{tgt}"] = " ".join(segs + [f"({c} never heard that {e['summary']}.)"])
            pid = f"{s['id']}|{c}"
            for v, st in V.items():
                for which, q in (("a", qa), ("b", qb)):
                    for wf in (1, 0):
                        a, b = (q["option_with_knowledge"], q["option_without_knowledge"]) if wf else (q["option_without_knowledge"], q["option_with_knowledge"])
                        for mode in ("P", "EU"):
                            f.write(json.dumps(dict(id=f"{pid}|{which}|{v}|{mode}|{wf}", correct=q["correct"], messages=[{"role": "user", "content": body(mode, c, st, q["question"], a, b)}]), ensure_ascii=False) + "\n"); n += 1
    print(len(pairs), "pairs,", n, "prompts")

elif stage == "analyze":
    for tag in sys.argv[2:]:
        acc = defaultdict(list)
        for l in open(f"{O}/runs/prompts_{tag}.jsonl"):
            o = json.loads(l); st, c, which, v, mode, wf = o["id"].split("|")
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[(st, c, which, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
        P = {k: sum(x) / len(x) for k, x in acc.items()}
        keys = sorted({(k[0], k[1]) for k in P})
        print(f"## cross-scope {tag}  ({len(keys)} pairs)  drop = P(know|full) - P(know|version)")
        for mode in ("P", "EU"):
            out = []
            for pos in ("pre", "post", "end"):
                on, off = [], []
                for st, c in keys:
                    for tgt, oth in (("a", "b"), ("b", "a")):
                        kt, ko = (st, c, tgt, f"{pos}_{tgt}", mode), (st, c, oth, f"{pos}_{tgt}", mode)
                        if kt in P and ko in P:
                            on.append(P[(st, c, tgt, "full", mode)] - P[kt]); off.append(P[(st, c, oth, "full", mode)] - P[ko])
                mo, mf = sum(on) / len(on), sum(off) / len(off)
                out.append(f"{pos}: targeted {mo:+.3f}  other {mf:+.3f}  specificity {mo - mf:+.3f}")
            print(f"  {mode}: " + " | ".join(out))
