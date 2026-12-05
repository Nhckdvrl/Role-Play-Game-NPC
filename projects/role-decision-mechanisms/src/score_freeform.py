"""Score free-form answers (gen_freeform.py) by which candidate place they name; no judge.
A candidate is named if its place phrase (lower case, leading article dropped) occurs in the answer, or if every content word
of it that the other candidate does not share occurs in the answer (in any order).  Per answer: target only
(correct), other only (wrong), both, neither.  Targets: act / belief -> believed place (cands[0]); world0 / world1 -> true place
(cands[1]).  Selection accuracy: share of (unit, narrative, wrapper, person) cases in which act is correct AND both world
answers are correct.  Trajectory-level bootstrap.  usage: score_freeform.py RUN.jsonl [RUN.jsonl ...]"""
import json
import random
import re
import sys
from collections import Counter, defaultdict


STOP = {"the", "a", "an", "of", "by", "in", "on", "under", "behind", "inside", "near", "next", "to", "at", "top"}


def norm(p):
    return re.sub(r"^(the|a|an)\s+", "", p.lower().strip())


def named(ans, place, other):
    """the answer names `place` if it contains the whole phrase, or every content word of `place` that the other candidate
    does not share (in any order), e.g. 'the airlock locker' for 'the locker by the airlock'"""
    if norm(place) in ans:
        return True
    words = set(re.findall(r"[a-z]+", ans)); oth = set(re.findall(r"[a-z]+", other.lower()))
    key = [w for w in re.findall(r"[a-z]+", place.lower()) if w not in STOP and w not in oth]
    return bool(key) and all(w in words for w in key)


def label(ans, target, other):
    a = ans.lower(); t, o = named(a, target, other), named(a, other, target)
    return "correct" if t and not o else "wrong" if o and not t else "both" if t and o else "neither"


def boot(per, n=2000):
    ks = sorted(per); v = [per[k] for k in ks]; r = random.Random(0)
    bs = sorted(sum(v[r.randrange(len(v))] for _ in v) / len(v) for _ in range(n))
    return sum(v) / len(v), bs[int(.025 * n)], bs[int(.975 * n) - 1]


for fn in sys.argv[1:]:
    L = {}; cnt = defaultdict(Counter); unfinished = 0
    for l in open(fn):
        o = json.loads(l); f = o["id"].split("|"); qk = f[-1]; bel, tru = o["cands"]
        tgt, oth = (bel, tru) if qk in ("act", "belief") else (tru, bel)
        lab = label(o["answer"], tgt, oth); L[o["id"]] = lab; cnt[(qk, f[7])][lab] += 1; unfinished += not o.get("finished", True)
    print(f"## {fn.split('/')[-1]}  (unfinished generations: {unfinished})")
    for qk in ("act", "belief", "world0", "world1"):
        for p in ("p1", "p3"):
            c = cnt[(qk, p)]; n = sum(c.values())
            print(f"   {qk:6s} {p}: correct {c['correct'] / n:.3f}  wrong {c['wrong'] / n:.3f}  both {c['both'] / n:.3f}  neither {c['neither'] / n:.3f}  (n={n})")
    sel = defaultdict(lambda: defaultdict(list))
    for case in {i.rsplit("|", 1)[0] for i in L}:
        f = case.split("|"); tr = f"{f[1]}|{f[2]}"; person = f[7]; kind = f[6]
        ok = all(L.get(f"{case}|{q}") == "correct" for q in ("act", "world0", "world1"))
        for sub in ("all", person) + (("noJSON1p",) if not (kind == "json" and person == "p1") else ()):
            sel[sub][tr].append(float(ok))
    for sub in ("all", "p1", "p3", "noJSON1p"):
        e = boot({t: sum(v) / len(v) for t, v in sel[sub].items()})
        print(f"   selection accuracy (act and both world) {sub:9s} {e[0]:.3f} [{e[1]:.3f},{e[2]:.3f}]")
