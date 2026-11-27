# Is MV leakage lexical entrainment? Leak per unknown probe = P_full - P_view (base, P+EU avg) vs word overlap
# between the secret segments and the knowledge option (beyond overlap with the rest of the story).
import json, math, os, re, sys
from collections import defaultdict
sys.path.insert(0, "/home/xiang/Role-Play-Game-NPC/projects/role-decision-mechanisms/src")
from build_mv import NOKNOW
MV = os.path.expanduser("~/rp_mech/mv"); sp = json.load(open(f"{MV}/mv_split.json"))["stories"]
S = {s["id"]: s for s in map(json.loads, open(f"{MV}/mv_clean.jsonl")) if sp[s["id"]] == "dev"}
STOP = set("the a an and or of to in on at for with from by is was were be been it its his her their they he she you your i my we our this that these those as not no but if then so do did does have has had will would can could should into out up down over about after before than there here who whom what which when where why how all any some more most very just also only own same such too s t".split())
W = lambda t: {w for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP and len(w) > 2}
for tag in ("qwen3_8b", "gemma3_12b", "llama31_8b"):
    acc = defaultdict(list)
    for l in open(os.path.expanduser(f"~/rp_mech/method/dev/runs/base_{tag}.jsonl")):
        o = json.loads(l); st, pid, v, mode, wf = o["id"].split("|")
        pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[(st, pid, v)].append((pa if wf == "1" else pb) / ((pa + pb) or 1))
    P = {k: sum(v) / len(v) for k, v in acc.items()}
    rows = []
    for s in S.values():
        ev = {e["eid"]: e for e in s["events"]}
        for q in s["probes"]:
            if q["correct"] != "without" or (s["id"], q["pid"], "full") not in P: continue
            c = q["character"]; unk = {e["eid"] for e in s["events"] if e["access"][c]["route"] in NOKNOW}
            sec = " ".join(g["text"] for g in s["segments"] if set(g.get("carries", [])) & unk)
            rest = " ".join(g["text"] for g in s["segments"] if not set(g.get("carries", [])) & unk)
            ow = W(q["option_with_knowledge"]); only = (W(sec) - W(rest)) & ow
            rows.append((P[(s["id"], q["pid"], "full")] - P[(s["id"], q["pid"], "view")], len(only) / max(1, len(ow))))
    lo = [d for d, x in rows if x == 0]; hi = [d for d, x in rows if x > 0]
    n = len(rows); mx = sum(x for _, x in rows) / n; my = sum(d for d, _ in rows) / n
    cov = sum((x - mx) * (d - my) for d, x in rows); vx = sum((x - mx) ** 2 for _, x in rows); vy = sum((d - my) ** 2 for d, _ in rows)
    print(f"{tag}: unknown probes {n}; option shares no secret-only word: {len(lo)} (leak {sum(lo)/len(lo):+.3f}) | shares >=1: {len(hi)} (leak {sum(hi)/len(hi):+.3f}) | r = {cov/math.sqrt(vx*vy):+.2f}")
