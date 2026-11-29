"""Task-interface transplant (FEEDBACK_REVIEW_2026-11-29b section 3): does the verbatim trained label switch on a computation that
can be re-installed in a label-less role-play prompt by an activation intervention, without retraining?

Paired prompts on the same story differ only by the label 'Question (about what you, X, will do or think): ':
  ON  = diag3 'hdr'  (persona + 'What has happened so far:' + label + 'Where do you look first ...')
  OFF = diag2 'wrap' (identical without the label)
Both end with the same fixed suffix (options differ by story; the last K tokens = 'Answer with the letter A or B only.' + chat
template + prefill are identical text).  For a layer L, v_L[k] = mean over donor stories and both option orders of
h_ON(L, -k) - h_OFF(L, -k) at the last K positions (balanced over orders, so no answer letter is carried).  v is added to OFF
prompts of held-out recipient stories (other half of the trajectories) at the same positions, one layer at a time.
Recipient readouts: FB P(belief place) (want up), IGN P(true place) (want .5), TB P(belief = true place) (keep), and the
out-of-character world question (diag6 world_pyou, want the true place) with the same vector added (must not move).
MODE (env): suffix  = the cross-story mean vector at the last K positions (above);
            qtpl    = cross-story mean vector at the fixed question-template tokens ('Where do you look first for') + the last K;
            story   = localisation, not transplant: the recipient's OWN ON residual copied into its OFF run over the whole aligned
                      tail (question start .. end; identical text in ON and OFF), one layer at a time.
usage: mech_task_vector.py MODEL_DIR TAG NARR OUT   env LAYERS (comma list, default every 4th), K (default 12), ALPHA (1.0), MODE"""
import json
import math
import os
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mech_common import layers_of, letter_ids, load, render  # noqa: E402

model_dir, tag, NARR, out = sys.argv[1:5]
H = os.path.expanduser; R = H("~/rp_mech/rewrite")
MODE = os.environ.get("MODE", "suffix"); K = int(os.environ.get("K", "12")); ALPHA = float(os.environ.get("ALPHA", "1.0"))
meta = {json.loads(l)["uid"]: json.loads(l) for l in open(H("~/rp_mech/worldgen/meta_test.jsonl"))}


def rows(fn, iface):
    d = {}
    for l in open(f"{R}/{fn}"):
        o = json.loads(l); f = o["id"].split("|")
        if f[6] == NARR and f[7] == iface:
            d["|".join(f[:6]) + "|" + f[9]] = o["messages"]
    return d


ON, OFF, WORLD = rows("diag3.jsonl", "hdr"), rows("diag2.jsonl", "wrap"), rows("diag6.jsonl", "world_pyou")
keys = sorted(k for k in OFF if k in ON)
traj = sorted({k.split("|")[1] + "|" + k.split("|")[2] for k in keys})
donor_t = set(traj[0::2]); donors = [k for k in keys if k.split("|")[1] + "|" + k.split("|")[2] in donor_t]
recips = [k for k in keys if k not in set(donors)]
tok, model = load(model_dir); ids = letter_ids(tok); LAY = layers_of(model); NL = len(LAY)
LAYERS = [int(x) for x in os.environ.get("LAYERS", ",".join(str(i) for i in range(0, NL, 4))).split(",")]
PREFILL = open(H(f"~/rp_mech/lifechoice/prefill_{tag}.txt")).read() if os.path.exists(H(f"~/rp_mech/lifechoice/prefill_{tag}.txt")) else "My choice: **"


QT = "Where do you look first for"
NT = 5   # template tokens used (the last NT of the span; the first token can merge with the preceding separator)


def enc(msgs):
    return torch.tensor([tok(render(tok, msgs, tag) + PREFILL, add_special_tokens=False)["input_ids"]], device=model.device)


def positions(msgs):
    """token positions (counted from the end, negative) of the question-template tokens and of the tail from the question start"""
    text = render(tok, msgs, tag) + PREFILL; e = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    T = len(e["input_ids"]); qs = text.rindex(QT); qe = qs + len(QT)
    tpl = [t - T for t, (a, b) in enumerate(e["offset_mapping"]) if b > a and a >= qs and b <= qe]
    tail = [t - T for t, (a, b) in enumerate(e["offset_mapping"]) if a >= qs]
    return tpl, tail


def run(x, add=None):
    """add = (layer, tensor[K, d]) added at the last K positions, or (layer, {negpos: vec}) added / ("set", layer, {negpos: vec})
    replacing at given positions; returns P(A) renormalised, and hiddens at the last K positions (or all positions if add == 'all')"""
    hs = {}; hooks = []
    for i, L in enumerate(LAY):
        def f(mod, inp, outp, i=i):
            h = outp[0] if isinstance(outp, tuple) else outp
            if isinstance(add, tuple) and add[0] == "set" and add[1] == i:
                h = h.clone()
                for p_, v_ in add[2].items():
                    h[0, p_] = v_.to(h.dtype)
                outp = (h,) + tuple(outp[1:]) if isinstance(outp, tuple) else h
            elif isinstance(add, tuple) and add[0] == i:
                h = h.clone()
                if isinstance(add[1], dict):
                    for p_, v_ in add[1].items():
                        h[0, p_] += v_.to(h.dtype)
                else:
                    h[0, -K:] += add[1].to(h.dtype)
                outp = (h,) + tuple(outp[1:]) if isinstance(outp, tuple) else h
            hh = (outp[0] if isinstance(outp, tuple) else outp)[0]
            hs[i] = hh.float() if add == "all" else hh[-K:].float()
            return outp
        hooks.append(L.register_forward_hook(f))
    try:
        lg = model(input_ids=x).logits[0, -1].float()
    finally:
        for h in hooks:
            h.remove()
    lp = torch.log_softmax(lg, -1); a, b = lp[ids["A"]].exp().item(), lp[ids["B"]].exp().item()
    return a / (a + b), hs


def score(k, p):
    m = meta[k.rsplit("|", 1)[0]]; wf = k.rsplit("|", 1)[1]; p0 = p if wf == "1" else 1 - p   # P(cands[0])
    typ = "FB" if m["false_belief"] else ("IGN" if m["belief"] is None else "TB")
    return typ, p0


with torch.no_grad():
    res = {}
    if MODE in ("suffix", "qtpl"):
        S = {}; n = 0
        for k in donors:
            _, h1 = run(enc(ON[k]), "all"); _, h0 = run(enc(OFF[k]), "all")
            t1, _ = positions(ON[k]); t0, _ = positions(OFF[k])
            if MODE == "qtpl" and (len(t1) < NT or len(t0) < NT):
                continue
            sel1 = (t1[-NT:] if MODE == "qtpl" else []) + list(range(-K, 0)); sel0 = (t0[-NT:] if MODE == "qtpl" else []) + list(range(-K, 0))
            for i in range(NL):
                d = torch.stack([h1[i][p1] - h0[i][p0] for p1, p0 in zip(sel1, sel0)])
                S[i] = d if i not in S else S[i] + d
            n += 1
        V = {i: S[i] / n for i in range(NL)}
    for cond in ["none"] + [f"L{i}" for i in LAYERS]:
        acc = {}
        for k in recips:
            if cond == "none":
                add = None
            elif MODE == "story":
                L_ = int(cond[1:]); _, h1 = run(enc(ON[k]), "all"); _, tail1 = positions(ON[k]); _, tail0 = positions(OFF[k])
                add = ("set", L_, {p0: h1[L_][p1] for p1, p0 in zip(tail1, tail0)})
            else:
                L_ = int(cond[1:]); t0, _ = positions(OFF[k]); sel0 = (t0[-NT:] if MODE == "qtpl" else []) + list(range(-K, 0))
                add = (L_, {p0: ALPHA * V[L_][j] for j, p0 in enumerate(sel0)})
            typ, p0 = score(k, run(enc(OFF[k]), add)[0]); acc.setdefault(typ, []).append(p0)
            if k in WORLD and MODE != "story":
                addw = None
                if add is not None:
                    tw = [t for t in positions(WORLD[k])[0]] if False else []
                    addw = (add[0], {p_: v_ for p_, v_ in add[1].items() if p_ >= -K})   # suffix part only (no question template in the world prompt)
                pw = run(enc(WORLD[k]), addw)[0]; wf = k.rsplit("|", 1)[1]; m = meta[k.rsplit("|", 1)[0]]
                pw0 = pw if wf == "1" else 1 - pw
                acc.setdefault("WORLD", []).append((1 - pw0) if m["false_belief"] else pw0)
        if cond == "none":
            ref = {}
            for k in recips:
                typ, p0 = score(k, run(enc(ON[k]))[0]); ref.setdefault(typ, []).append(p0)
            res["ON_ref"] = {t: sum(v) / len(v) for t, v in ref.items()}
            print("ON_ref", {t: round(v, 3) for t, v in res["ON_ref"].items()}, flush=True)
        res[cond] = {t: sum(v) / len(v) for t, v in acc.items()}
        print(cond, {t: round(v, 3) for t, v in res[cond].items()}, flush=True)
    json.dump(dict(tag=tag, narr=NARR, mode=MODE, K=K, alpha=ALPHA, n_recip=len(recips), res=res), open(out, "w"), indent=1)
