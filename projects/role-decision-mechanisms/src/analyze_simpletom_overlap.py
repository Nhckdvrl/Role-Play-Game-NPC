"""Item-level: does the access-fact bridge (D_kfact) help on SimpleToM because the reality action's WORDING names the
hidden fact?  Hypothesis: an access fact is executed when it contradicts an option at the surface ("X is not aware the
chips are moldy" vs option "report the moldy chips"), i.e. when no further inference from fact to valuation is needed.
Per story x template: P(naive) under D, D_kfact, D_del (from the E8 runs of the other session), and lexical overlap
between key_information and the reality action (content-word Jaccard / any shared content word).
usage: analyze_simpletom_overlap.py TAG [TAG ...]"""
import json
import math
import re
import sys
from collections import defaultdict

ST = "/home/xiang/rp_mech/simpletom"
STOP = set("""a an the of to in on at for with and or but is are was were be been being it its this that these those his her
their them they he she him you your i we our my me as by from into out up down over about after before not no do does did
has have had will would can could should may might just very some any all more most other such than then there here what
which who whom when where why how so if also own same only too s t""".split())
stories = {json.loads(l)["story_id"]: json.loads(l) for l in open(f"{ST}/story-data_test.jsonl")}


def words(t, drop=()):
    return {w for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP and len(w) > 2 and w not in drop}


def stem(ws):
    return {w[:5] for w in ws}


def load(tag):
    meta = {}
    for f in ("s1.jsonl", f"s2_{tag}.jsonl"):
        for l in open(f"{ST}/{f}"):
            o = json.loads(l); o.pop("messages", None); meta[o["id"]] = o
    P = defaultdict(list)
    for f in (f"s1_{tag}.jsonl", f"s2_{tag}.jsonl"):
        for l in open(f"{ST}/runs/{f}"):
            o = json.loads(l); m = meta.get(o["id"])
            if m is None:
                continue
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
            P[(m["story_id"], m["kind"], m["tpl"])].append((pa if m["good_letter"] == "A" else pb) / ((pa + pb) or 1.0))
    return {k: sum(v) / len(v) for k, v in P.items()}


for tag in sys.argv[1:]:
    P = load(tag)
    rows = []
    for sid, s in stories.items():
        qa = {q["question_id"].rsplit("_", 1)[1]: q for q in s["questions"]}
        naive, real = qa["action"]["answer_correct"], qa["action"]["answer_incorrect"]
        x = (s["entities"].get("Person X") or "").lower().split()
        kw, rw, nw = words(s["key_information"], x), words(real, x), words(naive, x)
        ov = len(stem(kw) & stem(rw - nw)) > 0  # reality action names something from the hidden fact (not shared with naive)
        for tpl in ("T1", "T2"):
            k = lambda kind: P.get((sid, kind, tpl))
            d, kf, de = k("D"), k("D_kfact"), k("D_del")
            if None in (d, kf, de):
                continue
            rows.append(dict(sid=sid, tpl=tpl, ov=ov, sev=s["severity_original"], d=d, kf=kf, de=de))
    print(f"## {tag}  ({len(rows)} story x template rows)")
    for tpl in ("T1", "T2"):
        for ov in (True, False):
            g = [r for r in rows if r["tpl"] == tpl and r["ov"] == ov]
            if not g:
                continue
            m = lambda key: sum(r[key] for r in g) / len(g)
            gap = m("de") - m("d")
            print(f"  {tpl} reality-action names hidden fact={str(ov):5s} n={len(g):4d}  P(naive): D {m('d'):.3f}  D_kfact {m('kf'):.3f}  "
                  f"D_del {m('de'):.3f}   bridge recovers {(m('kf') - m('d')) / gap if gap > 0.02 else float('nan'):.2f} of the removal gap")
    print()
