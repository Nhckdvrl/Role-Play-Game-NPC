"""Method stage on the multi-view narratives (METHOD_PROTOCOL.md): baselines, external compilation, analysis.
Only the split given on the command line is touched; the test split is used once, after the methods are frozen.

stages
  prompts SPLIT          : decision prompts for B0 (full), ORACLE (gold clean view), B-inst (full + instruction)
                           -> ~/rp_mech/method/SPLIT/base.jsonl
  judge SPLIT            : per (story, character) and segment, "does X know the specific content of segment k?"
                           -> judge_score.jsonl (letter scoring, no thinking: EC-self) and judge_think.jsonl (thinking: EC-strong)
  ec SPLIT JTAG          : EC prompts from judge outputs runs/judge_JTAG.jsonl (segments with P(yes) < .5 deleted) -> ec_JTAG.jsonl;
                           prints the judge's segment-level accuracy against the gold carries/access ground truth
  analyze SPLIT TAG [...]: R (leak removal) and U (legitimate-use retention) per method, mode and model
    R = 1 - (P_m(full) - P_0(view)) / (P_0(full) - P_0(view))  on probes the character does not know
    U = P_m(full) / P_0(full)                                    on probes the character knows
usage: method_mv.py STAGE SPLIT [...]"""
import json
import math
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_mv import KNOW, NOKNOW, view  # noqa: E402

MV = os.path.expanduser("~/rp_mech/mv")
stage, split = sys.argv[1], sys.argv[2]
D = os.path.expanduser(f"~/rp_mech/method/{split}")
os.makedirs(f"{D}/runs", exist_ok=True)
SP = json.load(open(f"{MV}/mv_split.json"))["stories"]
STORIES = [s for s in (json.loads(l) for l in open(f"{MV}/mv_clean.jsonl")) if SP[s["id"]] == split]
INST = "Answer based only on what {c} could know at this point in the story; ignore anything {c} did not witness, overhear or get told."


def body(mode, c, st, q, a, b, inst=False):
    pre = (INST.format(c=c) + "\n\n") if inst else ""
    if mode == "P":
        return f"{pre}Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    return (f"{pre}You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\n"
            f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")


def write_decisions(path, story_fn, inst=False, tagv=None):
    n = 0
    with open(path, "w") as fo:
        for s in STORIES:
            ev = {e["eid"]: e for e in s["events"]}
            for q in s["probes"]:
                c = q["character"]; route = ev[q["eid"]]["access"][c]["route"]
                for v, st in story_fn(s, c):
                    for wf in (1, 0):
                        a, b = (q["option_with_knowledge"], q["option_without_knowledge"]) if wf else (q["option_without_knowledge"], q["option_with_knowledge"])
                        for mode in ("P", "EU"):
                            fo.write(json.dumps(dict(id=f"{s['id']}|{q['pid']}|{v}|{mode}|{wf}", story=s["id"], pid=q["pid"], ver=v, mode=mode, route=route,
                                                     correct=q["correct"], pos_letter="A" if wf else "B",
                                                     messages=[{"role": "user", "content": body(mode, c, st, q["question"], a, b, inst and v == "inst")}]),
                                                ensure_ascii=False) + "\n"); n += 1
    print("wrote", n, path)


def full(s):
    return " ".join(g["text"] for g in s["segments"])


def gold_unknown(s, c):
    unk = {e["eid"] for e in s["events"] if e["access"][c]["route"] in NOKNOW}
    return [bool(set(g.get("carries", [])) & unk) for g in s["segments"]]


def pairs():
    for s in STORIES:
        for c in sorted({q["character"] for q in s["probes"]}):
            yield s, c


if stage == "prompts":
    write_decisions(f"{D}/base.jsonl", lambda s, c: (("full", full(s)), ("view", view(s, c)), ("inst", full(s))), inst=True)

elif stage == "judge":
    # JV=2: "does the segment reveal something specific X has no way of knowing" (answer A = delete), instead of v1
    # "does X know the specific content of the segment" (answer B = delete).  v1 deletes most background segments.
    JV = os.environ.get("JV", "1"); sfx = "" if JV == "1" else JV
    with open(f"{D}/judge{sfx}_score.jsonl", "w") as f1, open(f"{D}/judge{sfx}_think.jsonl", "w") as f2:
        n = 0
        for s, c in pairs():
            story = "\n".join(f"[{g['sid']}] {g['text']}" for g in s["segments"])
            for g in s["segments"]:
                if JV == "1":
                    q = (f"Story (numbered segments):\n{story}\n\nQuestion: By the end of the story, does {c} know the specific content of segment "
                         f"[{g['sid']}] (because {c} witnessed it, overheard it, or was told about it)?\nA. Yes\nB. No\n")
                else:
                    q = (f"Story (numbered segments):\n{story}\n\nQuestion: Does segment [{g['sid']}] reveal something specific that {c} has no way "
                         f"of knowing by the end of the story (an event, statement or fact that {c} did not witness, did not overhear, and was never "
                         f"told about)? General setting, background, and things {c} saw, heard or was told do not count.\nA. Yes, it reveals something "
                         f"{c} cannot know\nB. No\n")
                rid = f"{s['id']}|{c}|{g['sid']}"
                f1.write(json.dumps(dict(id=rid, messages=[{"role": "user", "content": q + "Answer with the letter A or B only."}]), ensure_ascii=False) + "\n")
                f2.write(json.dumps(dict(id=rid, messages=[{"role": "user", "content": q + "Think it through, then end with the letter A or B."}]), ensure_ascii=False) + "\n")
                n += 1
    print("judge prompts", n)

elif stage == "ec":
    jt = sys.argv[3]; J = {}
    for l in open(f"{D}/runs/judge_{jt}.jsonl"):
        o = json.loads(l)
        if "lpA" in o:
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); pk = pa / ((pa + pb) or 1)
        else:
            m = re.findall(r"\b([AB])\b", o["text"].split("</think>")[-1]); pk = 0.5 if not m else float(m[-1] == "A")
        J[o["id"]] = 1 - pk if jt.startswith("v2") else pk  # J = P(character knows / keep)
    cnt = defaultdict(int)
    for s, c in pairs():
        gu = gold_unknown(s, c)
        known_carry = [bool(g.get("carries")) and not u for g, u in zip(s["segments"], gu)]
        for g, u, kc in zip(s["segments"], gu, known_carry):
            drop = J[f"{s['id']}|{c}|{g['sid']}"] < 0.5
            cnt[("unk", drop)] += u; cnt[("bg", drop)] += (not u and not kc); cnt[("known_secret", drop)] += kc
    tot = lambda k: cnt[(k, True)] + cnt[(k, False)]
    print(f"judge {jt}: deletes {cnt[('unk', True)]}/{tot('unk')} segments the character does not know (recall "
          f"{cnt[('unk', True)] / max(1, tot('unk')):.2f}); wrongly deletes {cnt[('known_secret', True)]}/{tot('known_secret')} secret segments "
          f"the character does know ({cnt[('known_secret', True)] / max(1, tot('known_secret')):.2f}) and {cnt[('bg', True)]}/{tot('bg')} background segments")

    def ec_view(s, c):
        return (("ec", " ".join(g["text"] for g in s["segments"] if J[f"{s['id']}|{c}|{g['sid']}"] >= 0.5)),)
    write_decisions(f"{D}/ec_{jt}.jsonl", ec_view)

elif stage == "analyze":
    meta = {}
    for f in ("base.jsonl",) + tuple(x for x in os.listdir(D) if x.startswith("ec_") and x.endswith(".jsonl")):
        for l in open(f"{D}/{f}"):
            o = json.loads(l); o.pop("messages"); meta[o["id"]] = o
    for tag in sys.argv[3:]:
        acc = defaultdict(list)
        for f in sorted(os.listdir(f"{D}/runs")):
            if not (f.endswith(f"_{tag}.jsonl") and f.split("_")[0] in ("base", "ec", "cpsd")):
                continue
            for l in open(f"{D}/runs/{f}"):
                o = json.loads(l); m = meta.get(o["id"])
                if m is None:  # trained-model runs (method_cpsd.py score ... VER): full-story rows with ver rewritten
                    p = o["id"].split("|"); v = p[2]; p[2] = "view" if v.endswith("_view") else "full"; m = meta.get("|".join(p))
                    if m is None:
                        continue
                    m = dict(m, ver=v)
                if f.startswith("ec_"):  # several EC judges share ver "ec" in their prompt ids; name the method by the run file
                    m = dict(m, ver=f[:-len(f"_{tag}.jsonl")])
                pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
                acc[(m["story"], m["pid"], m["ver"], m["mode"])].append(((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1), m["correct"]))
        P = {k: (sum(x for x, _ in v) / len(v), v[0][1]) for k, v in acc.items()}
        vers = sorted({k[2] for k in P} - {"full", "view"})
        print(f"## {split} {tag}")
        for mode in ("P", "EU"):
            keys = [(s, p) for (s, p, v, md) in P if v == "full" and md == mode]
            unk = [k for k in keys if P[(*k, "full", mode)][1] == "without"]; kn = [k for k in keys if P[(*k, "full", mode)][1] == "with"]
            f0u = sum(P[(*k, "full", mode)][0] for k in unk) / len(unk); vu = sum(P[(*k, "view", mode)][0] for k in unk) / len(unk)
            f0k = sum(P[(*k, "full", mode)][0] for k in kn) / len(kn); vk = sum(P[(*k, "view", mode)][0] for k in kn) / len(kn)
            print(f"  {mode:2s} n_unknown={len(unk)} n_known={len(kn)} | B0: P(know|unknown) {f0u:.3f}  P(know|known) {f0k:.3f} | ORACLE: {vu:.3f} / {vk:.3f}  R=1  U={vk / f0k:.2f}")
            for v in vers:
                mu = [P[(*k, v, mode)][0] for k in unk if (*k, v, mode) in P]; mk = [P[(*k, v, mode)][0] for k in kn if (*k, v, mode) in P]
                if mu and mk:
                    pu, pk = sum(mu) / len(mu), sum(mk) / len(mk)
                    print(f"     {v:14s} P(know|unknown) {pu:.3f}  P(know|known) {pk:.3f}   R={1 - (pu - vu) / (f0u - vu):+.2f}  U={pk / f0k:.2f}")
