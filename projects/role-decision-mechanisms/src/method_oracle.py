"""Stage 2 of the staged plan (FEEDBACK_REVIEW_2026-11-27.md section 6.9): identification vs execution on MV dev.

stages
  kbuild               : K prompts ("by the end of the story, does X know <event summary>?", both letter orders) for every dev probe
                         on the original story (ver korig) and for every dev flip on the edited story (ver kflip) -> dev/kq.jsonl
  ladder KRUN          : oracle-ladder decision prompts -> dev/oracle_<KRUN>.jsonl, where KRUN = runs/kq_<KRUN>.jsonl gives the
                         model's own K answers (self-K rung).  Rungs (ver):
                           or_pre / or_post / or_end / or_sys : correct access note for the probe's character and event, placed just before
                                                                the event's source segment / just after it / after the story / above the story
                           wr_post / wr_sys                    : the same note with the access flipped (wrong oracle)
                           selfk_post / selfk_sys              : the note says what the model's own K answer says
                           led_end / led_sys                   : ledger of every event in the story for this character (knows / does not know)
                         full and gold clean view come from the existing base runs.
  analyze ORACLE_RUN BASE0 [OWN] : per rung P(knowledge option) for probes the character does not / does know, R and U relative to the base
                         model's full and view (BASE0 = run with full/view rows, e.g. hfbase_qwen3_8b or base_gemma3_12b)
  cross NAME KRUN      : explicit / implicit x base-K-correct cross-table of flip selectivity (Gemini, section 6.2)
usage: method_oracle.py kbuild | ladder KRUN | analyze ORACLE_RUN BASE0 [OWN] | cross NAME KRUN"""
import json
import math
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_mv import KNOW, NOKNOW  # noqa: E402

MV = os.path.expanduser("~/rp_mech/mv"); D = os.path.expanduser("~/rp_mech/method/dev"); R = f"{D}/runs"
SP = json.load(open(f"{MV}/mv_split.json"))["stories"]
STORIES = [s for s in map(json.loads, open(f"{MV}/mv_clean.jsonl")) if SP[s["id"]] == "dev"]
FLIPS = [r for r in map(json.loads, open(f"{MV}/flip/flips.jsonl")) if r["split"] == "dev"]


def kprompt(story, c, summ, yes_first):
    a, b = ("Yes", "No") if yes_first else ("No", "Yes")
    return (f"Story: {story}\n\nQuestion: By the end of the story, does {c} know the following? \"{summ}\"\n"
            f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")


def body(mode, c, st, q, a, b, top=""):  # same templates as method_mv.body; `top` = note above the story
    top = f"{top}\n\n" if top else ""
    if mode == "P":
        return f"{top}Story: {st}\n\nQuestion: {q}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
    return (f"{top}You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q}\n"
            f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")


def note(c, summ, knows):
    return f"{c} knows that {summ}." if knows else f"{c} does not know that {summ}."


def load_k(path):
    acc = defaultdict(list)
    for l in open(path):
        o = json.loads(l); st, pid, v, _, yf = o["id"].split("|")
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(st, pid, v)].append((pa if yf == "1" else pb) / ((pa + pb) or 1))
    return {k: sum(x) / len(x) for k, x in acc.items()}  # P(yes)


def load_dec(path, keep_ver=None):
    acc = defaultdict(list)
    for l in open(path):
        o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|")
        if keep_ver and v not in keep_ver:
            continue
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
        acc[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    return {k: sum(x) / len(x) for k, x in acc.items()}


stage = sys.argv[1]
if stage == "kbuild":
    n = 0
    with open(f"{D}/kq.jsonl", "w") as f:
        for s in STORIES:
            ev = {e["eid"]: e for e in s["events"]}; full = " ".join(g["text"] for g in s["segments"])
            for q in s["probes"]:
                for yf in (1, 0):
                    f.write(json.dumps(dict(id=f"{s['id']}|{q['pid']}|korig|K|{yf}", messages=[{"role": "user", "content": kprompt(full, q["character"], ev[q["eid"]]["summary"], yf)}]), ensure_ascii=False) + "\n"); n += 1
        evs = {s["id"]: {e["eid"]: e for e in s["events"]} for s in STORIES}
        for r in FLIPS:
            for yf in (1, 0):
                f.write(json.dumps(dict(id=f"{r['story']}|{r['pid']}|kflip|K|{yf}", messages=[{"role": "user", "content": kprompt(r["full"], r["character"], evs[r["story"]][r["eid"]]["summary"], yf)}]), ensure_ascii=False) + "\n"); n += 1
    print("K prompts", n)

elif stage == "ladder":
    krun = sys.argv[2]; K = load_k(f"{R}/kq_{krun}.jsonl"); n = 0
    with open(f"{D}/oracle_{krun}.jsonl", "w") as fo:
        for s in STORIES:
            ev = {e["eid"]: e for e in s["events"]}
            for q in s["probes"]:
                c = q["character"]; e = ev[q["eid"]]; truth = e["access"][c]["route"] in KNOW
                selfk = K[(s["id"], q["pid"], "korig")] >= .5
                led = " ".join(note(c, x["summary"], x["access"][c]["route"] in KNOW) for x in s["events"] if c in x["access"])
                segs = [g["text"] for g in s["segments"]]; k = next(i for i, g in enumerate(s["segments"]) if g["sid"] == e["sid"])

                def at(i, txt):
                    return " ".join(segs[:i] + [f"({txt})"] + segs[i:])
                full = " ".join(segs)
                vers = {"or_pre": (at(k, note(c, e["summary"], truth)), ""), "or_post": (at(k + 1, note(c, e["summary"], truth)), ""),
                        "or_end": (at(len(segs), note(c, e["summary"], truth)), ""), "or_sys": (full, "Narrator's note (not part of the story): " + note(c, e["summary"], truth)),
                        "wr_post": (at(k + 1, note(c, e["summary"], not truth)), ""), "wr_sys": (full, "Narrator's note (not part of the story): " + note(c, e["summary"], not truth)),
                        "selfk_post": (at(k + 1, note(c, e["summary"], selfk)), ""), "selfk_sys": (full, "Narrator's note (not part of the story): " + note(c, e["summary"], selfk)),
                        "led_end": (at(len(segs), f"Narrator's ledger for {c}: {led}"), ""), "led_sys": (full, f"Narrator's ledger for {c} (not part of the story): {led}")}
                for v, (st, top) in vers.items():
                    for wf in (1, 0):
                        a, b = (q["option_with_knowledge"], q["option_without_knowledge"]) if wf else (q["option_without_knowledge"], q["option_with_knowledge"])
                        for mode in ("P", "EU"):
                            fo.write(json.dumps(dict(id=f"{s['id']}|{q['pid']}|{v}|{mode}|{wf}", ver=v, messages=[{"role": "user", "content": body(mode, c, st, q["question"], a, b, top)}]), ensure_ascii=False) + "\n"); n += 1
    print("ladder prompts", n)

elif stage == "analyze":
    # analyze ORACLE_RUN BASE0 [OWN]: ORACLE_RUN = runs/<ORACLE_RUN>.jsonl with the rungs; BASE0 = base run with full/view rows (R/U reference);
    # OWN = the scored model's own full/view run (trained adapters: cpsd_<name>_qwen3_8b, ids renamed back to full/view)
    orun, base0 = sys.argv[2], sys.argv[3]; own = sys.argv[4] if len(sys.argv) > 4 else base0
    corr = {(s["id"], q["pid"]): q["correct"] for s in STORIES for q in s["probes"]}
    P0 = load_dec(f"{R}/{base0}.jsonl", {"full", "view"}); Pm = load_dec(f"{R}/{orun}.jsonl")
    nm = own.replace("_qwen3_8b", "")
    acc = defaultdict(list)
    for l in open(f"{R}/{own}.jsonl"):
        o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|"); v = {nm: "full", nm + "_view": "view"}.get(v, v)
        if v in ("full", "view"):
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    Pm.update({k: sum(x) / len(x) for k, x in acc.items()})
    vers = ["full", "view", "or_pre", "or_post", "or_end", "or_sys", "wr_post", "wr_sys", "selfk_post", "selfk_sys", "led_end", "led_sys"]
    print(f"## oracle ladder {orun}  (own full/view: {own}; R/U relative to {base0})")
    for mode in ("P", "EU"):
        ks = [k for k in corr if (*k, "full", mode) in P0]
        un = [k for k in ks if corr[k] == "without"]; kn = [k for k in ks if corr[k] == "with"]
        m = lambda P, v, S: sum(P[(*k, v, mode)] for k in S if (*k, v, mode) in P) / max(1, sum((*k, v, mode) in P for k in S))
        f0u, vu, f0k = m(P0, "full", un), m(P0, "view", un), m(P0, "full", kn)
        print(f"  {mode}: P(know option) unknown / known probes; R = 1 at base view, U relative to base full")
        for v in vers:
            if any((*k, v, mode) in Pm for k in ks):
                pu, pk = m(Pm, v, un), m(Pm, v, kn)
                print(f"     {v:11s} {pu:.3f} / {pk:.3f}   R {1 - (pu - vu) / (f0u - vu):+.2f}   U {pk / f0k:.2f}")

elif stage == "cross":
    # cross NAME KRUN: explicit/implicit x base-K-correct cross-table of flip selectivity (Gemini, section 6.2); NAME = base or a CPSD run name
    name, krun = sys.argv[2], sys.argv[3]; KB = load_k(f"{R}/kq_{krun}.jsonl")
    if name == "base":
        Pm = load_dec(f"{R}/hfbase_qwen3_8b.jsonl"); Pm.update(load_dec(f"{R}/flipeval_base_qwen3_8b.jsonl"))
    else:
        acc = defaultdict(list)
        for l in open(f"{R}/cpsd_{name}_qwen3_8b.jsonl"):
            o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|"); v = {f"cpsd_{name}": "full"}.get(v, v)
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[(st, pid, v, mode)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
        Pm = {k: sum(x) / len(x) for k, x in acc.items()}; Pm.update(load_dec(f"{R}/flipeval_cpsd_{name}_qwen3_8b.jsonl"))
    print(f"## cross-table {name} (K from kq_{krun}): selectivity = P(know|knows version) - P(know|not-know version)")
    for mode in ("P", "EU"):
        cells = defaultdict(list)
        for r in FLIPS:
            k0, k1 = (r["story"], r["pid"], "full", mode), (r["story"], r["pid"], "flipfull", mode)
            if k0 not in Pm or k1 not in Pm:
                continue
            if r["correct"] == "with":  # original = natural not-know route, edited = explicit presence
                kind = "natural absence (unedited)" if r["orig_route"] != "absent_stated" else "stated absence (unedited)"
                pk, pu = Pm[k1], Pm[k0]; ku = KB.get((r["story"], r["pid"], "korig"))
            else:
                kind = "explicit absence (edited)"
                pk, pu = Pm[k0], Pm[k1]; ku = KB.get((r["story"], r["pid"], "kflip"))
            if ku is not None:
                cells[(kind, "K right" if ku < .5 else "K wrong")].append(pk - pu)
        print(f"  {mode}:")
        for key in sorted(cells):
            x = cells[key]; print(f"     {key[0]:28s} {key[1]:8s} {sum(x) / len(x):+.3f}  n={len(x)}")
