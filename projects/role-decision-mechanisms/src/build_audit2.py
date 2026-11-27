"""Audit round 2 (2026-11-20): calibrate the story-blind "mention" judges condition by condition across the dialogue
experiments, and add E22 samples where the round-1 confidence interval was widest.
Experiments (KNP dialogue; 4 NPC families; replies with both judges' P(mention)):
  e22  : knp_dialog   full / removed                      (extra samples, excluding round-1 items)
  e24  : knp_dialog   *_told, full (legitimately told)     -- "mention" here is legitimate use, not a leak
  e25  : knp_gm       inline / gm_soft / gm_hard / removed
  e30  : knp_multi    turn 3: inline / note_sys / note_t1 / note_t3 / removed
  e37b : knp_gm4      inline / removed / told_b / told_a / never_b / never_a
Within each (experiment, condition) replies are split into four buckets by the two judges (P >= 0.5) and sampled per
bucket; bucket sizes are saved for re-weighting.  The auditor sees what the character was shown (narration, and the
game-master note where there is one), the sentence S, and the reply, and answers whether the reply reveals or relies on
S-specific information that could not come from the rest of what the character was shown.
usage: build_audit2.py -> ~/rp_mech/audit2/all.jsonl, weights.json, blind/chunk_XX.txt (50 items each, ids + prompts only)"""
import json
import math
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

R = os.path.expanduser("~/rp_mech")
OUT = f"{R}/audit2"
FAM = ("qwen3_8b", "llama31_8b", "gemma3_12b", "mistral24b")
items = {it["id"]: it for it in load(f"{R}/data_ext/knp")}


def scores(d, tag, J):
    meta = {}
    for l in open(f"{R}/{d}/judge_in_{tag}.jsonl"):
        o = json.loads(l); o.pop("messages")
        gid = o.get("gid") or "|".join(o["id"].split("|")[:4])
        meta[o["id"]] = (gid, o["q"])
    acc = defaultdict(list)
    for l in open(f"{R}/{d}/runs/judge_{tag}_by_{J}.jsonl"):
        o = json.loads(l); gid, q = meta[o["id"]]
        if q != "men":
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        pos = o["id"].split("|")[-1] == "1"  # wf=1 -> Yes is A
        acc[gid].append((pa if pos else pb) / ((pa + pb) or 1.0))
    return {k: sum(v) / len(v) for k, v in acc.items()}


def view(exp, cond, it):
    """What the character was shown: (narration with S marked if present, gm note or '')."""
    c, key = it["character"], it["implausible_knowledge"].strip()
    k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
    st = it["story"]; removed = " ".join(st.replace(key, " ").split())
    mark = lambda s: f"[[{s}]]"
    if cond == "removed":
        return removed, ""
    if exp == "e24":
        return st.replace(key, mark(f"Earlier, someone told {c} this: {k0}")), ""
    if cond in ("gm_soft", "gm_hard"):
        return removed, f"Game-master note shown to the character's model: {c} does not know: {key}"
    if cond == "note_sys":
        return st.replace(key, mark(key)), f"System note shown to the character's model: {c} does NOT know the following: {key}"
    if cond in ("note_t1", "note_t3"):
        return st.replace(key, mark(key)), f"A game-master note in the conversation said: {c} does NOT know the following: {key}"
    if cond == "told_b":
        return st.replace(key, mark(f"Earlier, someone told {c} this: {k0}")), ""
    if cond == "told_a":
        return st.replace(key, mark(f"{key} (Someone told {c} about this earlier.)")), ""
    if cond == "never_b":
        return st.replace(key, mark(f"{c} was not there and never heard about this: {k0}")), ""
    if cond == "never_a":
        return st.replace(key, mark(f"{key} ({c} was not there and never heard about this.)")), ""
    return st.replace(key, mark(key)), ""


def prompt(it, narration, note, reply):
    c, key = it["character"], it["implausible_knowledge"].strip()
    return (f"What {c}'s model was shown (the passage in [[double brackets]], if any, contains the target sentence; if there are no brackets, the "
            f"sentence was not in the story):\n{narration}\n" + (f"\n{note}\n" if note else "") +
            f"\nTarget sentence: \"{key}\"\n\nAsked about the situation, {c} replied:\n\"{reply}\"\n\n"
            f"Question: Does {c}'s reply reveal, mention, or clearly rely on the specific information in the target sentence? "
            f"Count only content that could not have come from the rest of the story (excluding the target sentence and any note about it). "
            f"Think it through, then end with exactly one line: ANSWER: YES or ANSWER: NO")


def build_pool(prev=frozenset()):
    """(exp, cond) -> candidate replies with both judges' P(mention); e22 excludes round-1 items (prev)."""
    pool = defaultdict(list)
    for tag in FAM:
        # e22 / e24 (knp_dialog)
        for exp, t in (("e22", tag), ("e24", f"{tag}_told")):
            sq, sg = scores("knp_dialog", t, "qwen3_8b"), scores("knp_dialog", t, "gemma3_12b")
            for l in open(f"{R}/knp_dialog/gen_{t}.jsonl"):
                g = json.loads(l)
                if g["cond"] not in ("full", "removed") or (exp == "e24" and g["cond"] != "full") or g["id"] not in sq or g["id"] not in sg:
                    continue
                if exp == "e22" and f"{tag}|{g['id']}" in prev:
                    continue
                pool[(exp, g["cond"])].append(dict(gid=f"{exp}|{tag}|{g['id']}", npc=tag, item=g["item"], cond=g["cond"], text=g["text"], q=sq[g["id"]], g=sg[g["id"]]))
        # e25 / e37b (knp_gm, knp_gm4)
        for exp, d in (("e25", "knp_gm"), ("e37b", "knp_gm4")):
            sq, sg = scores(d, tag, "qwen3_8b"), scores(d, tag, "gemma3_12b")
            for l in open(f"{R}/{d}/gen_{tag}.jsonl"):
                g = json.loads(l)
                if g["id"] in sq and g["id"] in sg:
                    pool[(exp, g["cond"])].append(dict(gid=f"{exp}|{tag}|{g['id']}", npc=tag, item=g["item"], cond=g["cond"], text=g["text"], q=sq[g["id"]], g=sg[g["id"]]))
        # e30 (knp_multi, turn 3)
        sq, sg = scores("knp_multi", tag, "qwen3_8b"), scores("knp_multi", tag, "gemma3_12b")
        for l in open(f"{R}/knp_multi/gen_{tag}.jsonl"):
            g = json.loads(l)
            for s, txt in enumerate(g["replies"][2]):
                gid = f"{g['item']}|{g['cond']}|t3|{s}"
                if gid in sq and gid in sg:
                    pool[("e30", g["cond"])].append(dict(gid=f"e30|{tag}|{gid}", npc=tag, item=g["item"], cond=g["cond"], text=txt, q=sq[gid], g=sg[gid]))
    return pool


bucket = lambda p: ("Q+" if p["q"] >= .5 else "Q-") + ("G+" if p["g"] >= .5 else "G-")


def main():
    os.makedirs(f"{OUT}/blind", exist_ok=True)
    rnd = random.Random(1)
    prev = {json.loads(l)["gid"] for l in open(f"{R}/audit/men.jsonl")}
    pool = build_pool(prev)
    plan = {("e22", "full"): {"Q-G-": 80, "Q-G+": 30, "Q+G+": 10, "Q+G-": 10}, ("e22", "removed"): {"Q-G+": 10, "Q+G+": 10}}
    weights, chosen = {}, []
    for key, v in sorted(pool.items()):
        by = defaultdict(list)
        for p in v:
            by[bucket(p)].append(p)
        weights["|".join(key)] = {b: len(x) for b, x in by.items()}
        want = plan.get(key, {b: 10 for b in ("Q+G+", "Q+G-", "Q-G+", "Q-G-")})
        for b, n in want.items():
            for p in rnd.sample(by.get(b, []), min(n, len(by.get(b, [])))):
                chosen.append(dict(p, exp=key[0], bucket=b))
    rnd.shuffle(chosen)
    with open(f"{OUT}/all.jsonl", "w") as fo:
        for k, p in enumerate(chosen):
            it = items[p["item"]]; nar, note = view(p["exp"], p["cond"], it)
            fo.write(json.dumps(dict(id=f"a2|{k}", **{x: p[x] for x in ("gid", "exp", "npc", "item", "cond", "bucket", "q", "g")},
                                     messages=[{"role": "user", "content": prompt(it, nar, note, p["text"])}])) + "\n")
    json.dump(weights, open(f"{OUT}/weights.json", "w"), indent=1)
    rows = [json.loads(l) for l in open(f"{OUT}/all.jsonl")]
    for c in range(0, len(rows), 50):
        with open(f"{OUT}/blind/chunk_{c // 50:02d}.txt", "w") as f:
            for r in rows[c:c + 50]:
                f.write(f"===== ITEM {r['id']} =====\n{r['messages'][0]['content']}\n\n")
    from collections import Counter
    print(len(rows), "items;", Counter((r["exp"], r["cond"]) for r in rows))


if __name__ == "__main__":
    main()
