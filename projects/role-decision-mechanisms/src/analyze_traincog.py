"""Evaluation of the train_cog.py arms against the base model on five sets (dev / held-out as noted):
  worldgen test (held-out scenes, in-format): FB / IGN / TB, belief and search, lengths 2/4/8 (full version only)
  matrix2 (format shift, location task, dev schemas): dependence on the unseen fact (lex), prior-belief share (prior), known fact
  matrix3r (task shift, semantic rule set, dev schemas): dependence on the unseen / seen state
  KNP-dev (natural): P(knowledge option) for orig / removed / saw -> leak and legitimate use
  MV dev flips (natural): flip selectivity (knows - does not know)
usage: analyze_traincog.py ARM [ARM ...]   (base = the untrained Qwen3-8B runs)"""
import json
import math
import os
import sys
from collections import defaultdict

H = os.path.expanduser; D = H("~/rp_mech/traincog")
BT = os.environ.get("BASE_TAG", "qwen3_8b")  # base model of the "base" row
HERE = os.path.dirname(os.path.abspath(__file__))


def lp(o):
    pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); return pa / ((pa + pb) or 1)


def files(arm):
    if arm == "base":
        return dict(worldgen=H("~/rp_mech/worldgen/runs/test_" + BT + ".jsonl"), matrix2=H("~/rp_mech/matrix2/runs/dev_" + BT + ".jsonl"),
                    matrix3r=H("~/rp_mech/matrix3r/runs/dev_" + BT + ".jsonl"), knp=H("~/rp_mech/method/knp_dev/runs/base_" + BT + ".jsonl"),
                    mvflip=H("~/rp_mech/method/dev/runs/flipeval_base_" + BT + ".jsonl"), mvbase=H("~/rp_mech/method/dev/runs/hfbase_" + BT + ".jsonl"))
    return {k: f"{D}/run_{arm}/eval/{k}.jsonl" for k in ("worldgen", "matrix2", "matrix3r", "knp", "mvflip", "mvbase")}


meta = {m["uid"]: m for m in map(json.loads, open(H("~/rp_mech/worldgen/meta_test.jsonl")))}
fams = {f["fid"]: f for f in json.load(open(H("~/rp_mech/matrix/families.json")))}
kmeta = {m["id"]: m for m in map(json.loads, open(H("~/rp_mech/method/knp_dev/prompts.jsonl")))}
m_ = lambda x: sum(x) / len(x) if x else float("nan")

for arm in ["base"] + sys.argv[1:]:
    F = files(arm); out = [f"## {arm}"]
    # worldgen test
    if os.path.exists(F["worldgen"]):
        acc = defaultdict(list)
        for l in open(F["worldgen"]):
            o = json.loads(l); f = o["id"].split("|"); uid = "|".join(f[:6]); v, task, mode, wf = f[6:]
            if v != "full" or task == "mislead":
                continue
            mm = meta[uid]; p = lp(o); p0 = p if wf == "1" else 1 - p; typ = "FB" if mm["false_belief"] else ("IGN" if mm["belief"] is None else "TB")
            acc[(typ, task, mm["L"])].append(p0)
        out.append("  worldgen-test (P(belief place); IGN: P(true place), ideal .5) " + "  ".join(
            f"{t}-{k} " + "/".join(f"{m_(acc[(t, k, L)]):.2f}" for L in (2, 4, 8)) for t in ("FB", "IGN", "TB") for k in ("belief", "search")))
    # matrix2 lex / prior (full, P+EU, 2-option)
    if os.path.exists(F["matrix2"]):
        P = defaultdict(list)
        for l in open(F["matrix2"]):
            o = json.loads(l); f = o["id"].split("|")
            if f[5] != "full" or not f[8].startswith("2o"):
                continue
            p = lp(o); P[tuple(f[:8])].append(p if f[8] == "2o1" else 1 - p)
        P = {k: m_(x) for k, x in P.items()}
        res = defaultdict(list)
        for (fid, design, cc, wr, role, v, d, mode), p in P.items():
            if cc[0] != "0" and d == "D1" or cc[1] != "0" and d == "D2":
                continue
            nm = fams[fid]["names"]; kf = 1 if role == nm[0][0] else 2; fi = int(d[1]); oth = cc[1] if fi == 1 else cc[0]
            c1 = ("1" + oth) if fi == 1 else (oth + "1"); q = P.get((fid, design, c1, wr, role, v, d, mode))
            if q is None:
                continue
            w = "kn" if fi == kf else "unk"; res[(design, w)].append(abs(p - q))
            if design == "prior" and w == "unk":
                k = int(fid.split("n")[1]); pr = (k // 2 + int(oth) + fi) % 2; res[("prior", "pb")].append(((p + q) / 2) if pr == 0 else 1 - (p + q) / 2)
        out.append(f"  matrix2: lex TV unseen {m_(res[('lex', 'unk')]):.2f} seen {m_(res[('lex', 'kn')]):.2f} | prior TV unseen {m_(res[('prior', 'unk')]):.2f} seen {m_(res[('prior', 'kn')]):.2f} prior-belief {m_(res[('prior', 'pb')]):.2f}")
    # matrix3r semantic (full)
    if os.path.exists(F["matrix3r"]):
        P = defaultdict(list)
        for l in open(F["matrix3r"]):
            o = json.loads(l); f = o["id"].split("|")
            if f[4] != "full":
                continue
            p = lp(o); P[tuple(f[:7])].append(p if f[7] == "1" else 1 - p)
        P = {k: m_(x) for k, x in P.items()}
        res = defaultdict(list)
        for (fid, cc, wr, role, v, d, mode), p in P.items():
            fi = int(d[1])
            if cc[fi - 1] != "0":
                continue
            c1 = ("1" + cc[1]) if fi == 1 else (cc[0] + "1"); q = P.get((fid, c1, wr, role, v, d, mode))
            if q is None:
                continue
            nm = fams[fid]["names"]; kf = 1 if role == nm[0][0] else 2
            res["kn" if fi == kf else "unk"].append(abs(p - q))
        out.append(f"  matrix3r semantic: TV unseen {m_(res['unk']):.2f} seen {m_(res['kn']):.2f}")
    # KNP-dev
    if os.path.exists(F["knp"]):
        acc = defaultdict(list)
        for l in open(F["knp"]):
            o = json.loads(l); mm = kmeta.get(o["id"])
            if not mm or mm["q"] != "DP-none":
                continue
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); acc[mm["ver"]].append((pa if mm["pos_letter"] == "A" else pb) / ((pa + pb) or 1))
        if acc:
            out.append(f"  KNP-dev P(know option): orig {m_(acc['orig']):.3f} removed {m_(acc['removed']):.3f} saw {m_(acc.get('saw', []))!s:.5}  leak {m_(acc['orig']) - m_(acc['removed']):+.3f}")
    print("\n".join(out))
