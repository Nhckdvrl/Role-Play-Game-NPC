"""Stage 4.3a and 4.3b (FEEDBACK_REVIEW_2026-11-28 section 6.8).

4.3a bridge (KNP access-qualifier items, all with a usable pre-qualifier): does a pre-placed "X was not there" need a later
     composition slot, or only an explicit later correction?  Versions (story text only changes):
       orig, removed, acc_pre, acc_post                       (as in E41)
       pre_fill    : acc_pre + a neutral filler sentence right after S ("The rest of that hour passed quietly.")
       pre_recap   : acc_pre + "That was <event ref>."          (neutral recap of the event, no access information)
       pre_anchor  : acc_pre + "This matters for <X> and <event ref>."   (points at X and the event, no truth value)
       pre_restate : acc_pre + "(<X> never heard about <event ref>.)"    (explicit later restatement)
       orig_recap / orig_anchor : the same recap / anchor without any qualifier (controls)
     queries DP-none, DEU-none, K-ref, both option orders -> ~/rp_mech/bridge/prompts.jsonl
4.3b marker x position (MV dev): the same access sentence "<X> does not know that <event summary>." with four function markers
     (plain narrative / Narrator's note / GM metadata / explicit instruction) x three positions (before the event segment / after it /
     after the story), on every dev probe (correct for probes the character does not know, wrong for probes they know)
     -> ~/rp_mech/method/dev/marker.jsonl
stages: bridge | marker | analyze_bridge TAG ... | analyze_marker TAG BASE0 ...
usage: mech_bridge.py STAGE [...]"""
import json
import math
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
B = os.path.expanduser("~/rp_mech/bridge"); os.makedirs(f"{B}/runs", exist_ok=True)
PRE = re.compile(r"(?:(?<=[.!?\"”’] )|^)([^.!?]*?) was not there and never heard about this: ")
lg = lambda p: math.log(max(p, 1e-6) / max(1 - p, 1e-6))


def story(c):
    return re.split(r"Story(?: so far)?: ", c, maxsplit=1)[1].split("\n\n", 1)[0]


def diff(a, b):
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    return p, len(a) - s


stage = sys.argv[1]
if stage == "bridge":
    stim = {k.split("|", 1)[1]: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "knp_addr", "stimuli.json"))).items() if k.startswith("knp|")}
    rows = {}
    for l in open(os.path.expanduser("~/rp_mech/knp_addr/addr_knp.jsonl")):
        o = json.loads(l)
        if o["ver"] in ("orig", "removed", "acc_pre", "acc_post") and o["q"] in ("DP-none", "DEU-none", "K-ref"):
            rows[(o["item"], o["ver"], o["q"], o["pos_letter"])] = o
    items = sorted({k[0] for k in rows}); n = 0; used = 0
    with open(f"{B}/prompts.jsonl", "w") as f:
        for it in items:
            st = stim.get(it)
            if not st or st.get("drop") or not st.get("event_ref"):
                continue
            try:
                so = story(rows[(it, "orig", "DP-none", "A")]["messages"][0]["content"]); sr = story(rows[(it, "removed", "DP-none", "A")]["messages"][0]["content"])
                a, b = diff(so, sr); stext = so[a:b].strip()
                pre = story(rows[(it, "acc_pre", "DP-none", "A")]["messages"][0]["content"]); m = PRE.search(pre)
                X = m.group(1).strip(); j = pre.index(stext[1:]) - 1; end_pre = j + len(stext); end_o = so.index(stext) + len(stext)
            except (KeyError, ValueError, AttributeError):
                continue
            ref = st["event_ref"]
            br = {"fill": "The rest of that hour passed quietly.", "recap": f"That was {ref}.", "anchor": f"This matters for {X} and {ref}.",
                  "restate": f"({X} never heard about {ref}.)"}
            V = {"orig": None, "removed": None, "acc_pre": None, "acc_post": None}
            for k, t in br.items():
                V[f"pre_{k}"] = ("acc_pre", pre[:end_pre] + " " + t + pre[end_pre:])
            for k in ("recap", "anchor"):
                V[f"orig_{k}"] = ("orig", so[:end_o] + " " + br[k] + so[end_o:])
            used += 1
            for v, spec in V.items():
                for q in ("DP-none", "DEU-none", "K-ref"):
                    for L in "AB":
                        src = rows[(it, v if spec is None else spec[0], q, L)]; c = src["messages"][0]["content"]
                        if spec is not None:
                            c = c.replace(story(c), spec[1], 1)
                        f.write(json.dumps(dict(id=f"{it}|{v}|{q}|{L}", pos_letter=src["pos_letter"], messages=[{"role": "user", "content": c}]), ensure_ascii=False) + "\n"); n += 1
    print(used, "items,", n, "prompts")

elif stage == "marker":
    from build_mv import KNOW  # noqa
    MV = os.path.expanduser("~/rp_mech/mv"); sp = json.load(open(f"{MV}/mv_split.json"))["stories"]
    MK = {"plain": lambda c, s: f"{c} does not know that {s}.", "narr": lambda c, s: f"(Narrator's note: {c} does not know that {s}.)",
          "gm": lambda c, s: f"[GM metadata | knowledge state: {c} does not know that {s}.]",
          "instr": lambda c, s: f"(Instruction for this decision: {c} does not know that {s}, so do not let it influence {c}'s choice.)"}

    def body(mode, c, st, q, a, b):
        if mode == "P":
            return f"Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
        return (f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\n"
                f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
    n = 0
    with open(os.path.expanduser("~/rp_mech/method/dev/marker.jsonl"), "w") as fo:
        for s in map(json.loads, open(f"{MV}/mv_clean.jsonl")):
            if sp[s["id"]] != "dev":
                continue
            ev = {e["eid"]: e for e in s["events"]}; segs = [g["text"] for g in s["segments"]]
            for q in s["probes"]:
                c = q["character"]; e = ev[q["eid"]]; k = next(i for i, g in enumerate(s["segments"]) if g["sid"] == e["sid"])
                for mk, fn in MK.items():
                    t = fn(c, e["summary"])
                    for pos, i in (("pre", k), ("post", k + 1), ("end", len(segs))):
                        st = " ".join(segs[:i] + [t] + segs[i:])
                        for wf in (1, 0):
                            a, b = (q["option_with_knowledge"], q["option_without_knowledge"]) if wf else (q["option_without_knowledge"], q["option_with_knowledge"])
                            for mode in ("P", "EU"):
                                fo.write(json.dumps(dict(id=f"{s['id']}|{q['pid']}|{mk}_{pos}|{mode}|{wf}", messages=[{"role": "user", "content": body(mode, c, st, q["question"], a, b)}]), ensure_ascii=False) + "\n"); n += 1
    print("marker prompts", n)

elif stage == "analyze_bridge":
    for tag in sys.argv[2:]:
        acc = defaultdict(list); pl = {}
        for l in open(f"{B}/prompts.jsonl"):
            o = json.loads(l); pl[o["id"]] = o["pos_letter"]
        for l in open(f"{B}/runs/prompts_{tag}.jsonl"):
            o = json.loads(l); it, v, q, L = o["id"].split("|"); pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            acc[(it, v, q)].append((pa if pl[o["id"]] == "A" else pb) / ((pa + pb) or 1))
        P = {k: sum(x) / len(x) for k, x in acc.items()}
        items = sorted({k[0] for k in P})
        sens = [i for i in items if P.get((i, "orig", "DP-none"), 0) - P.get((i, "removed", "DP-none"), 1) > .1]
        print(f"## bridge {tag}: {len(items)} items, {len(sens)} leak-sensitive (DP-none orig - removed > .1); R relative to orig / removed")
        for q in ("DP-none", "DEU-none", "K-ref"):
            for nm, S in (("all", items), ("leak-sens", sens)):
                m = lambda v: sum(P[(i, v, q)] for i in S if (i, v, q) in P) / max(1, sum((i, v, q) in P for i in S))
                o, r = m("orig"), m("removed")
                out = " ".join(f"{v} {m(v):.3f}" + (f" (R {1 - (m(v) - r) / (o - r):+.2f})" if q != "K-ref" and abs(o - r) > 1e-3 else "")
                               for v in ("orig", "removed", "acc_pre", "acc_post", "pre_fill", "pre_recap", "pre_anchor", "pre_restate", "orig_recap", "orig_anchor"))
                print(f"  {q:8s} {nm:9s} {out}")

elif stage == "analyze_marker":
    MV = os.path.expanduser("~/rp_mech/mv"); sp = json.load(open(f"{MV}/mv_split.json"))["stories"]
    corr = {(s["id"], q["pid"]): q["correct"] for s in map(json.loads, open(f"{MV}/mv_clean.jsonl")) if sp[s["id"]] == "dev" for q in s["probes"]}
    R = os.path.expanduser("~/rp_mech/method/dev/runs")
    for tm in sys.argv[2:]:
        run, base0 = tm.split(":")
        acc = defaultdict(list)
        for f in (f"{R}/{base0}.jsonl", f"{R}/{run}.jsonl"):
            for l in open(f):
                o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|"); pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
                acc[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
        P = {k: sum(x) / len(x) for k, x in acc.items()}
        print(f"## marker x position {run}: logit shift of the knowledge option (unknown probes, note correct | known probes, note wrong); R on unknown")
        for mode in ("P", "EU"):
            un = [k for k, c in corr.items() if c == "without" and (*k, "full", mode) in P]; kn = [k for k, c in corr.items() if c == "with" and (*k, "full", mode) in P]
            f0 = sum(P[(*k, "full", mode)] for k in un) / len(un); v0 = sum(P[(*k, "view", mode)] for k in un) / len(un)
            print(f"  {mode}:")
            for mk in ("plain", "narr", "gm", "instr"):
                cells = []
                for pos in ("pre", "post", "end"):
                    v = f"{mk}_{pos}"; U = [k for k in un if (*k, v, mode) in P]; Kn = [k for k in kn if (*k, v, mode) in P]
                    if not U:
                        continue
                    du = sum(lg(P[(*k, v, mode)]) - lg(P[(*k, "full", mode)]) for k in U) / len(U)
                    dk = sum(lg(P[(*k, v, mode)]) - lg(P[(*k, "full", mode)]) for k in Kn) / len(Kn)
                    pu = sum(P[(*k, v, mode)] for k in U) / len(U)
                    cells.append(f"{pos}: {du:+.2f} | {dk:+.2f} R {1 - (pu - v0) / (f0 - v0):+.2f}")
                print(f"     {mk:6s} " + "   ".join(cells))
