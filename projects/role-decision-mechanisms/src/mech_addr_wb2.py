"""Stage 3 of the staged plan (FEEDBACK_REVIEW_2026-11-27.md sections 6.4, 6.9): E42 follow-ups on the KNP access-qualifier items.

Length-matched qualifier variants are built from the E42 stimuli by string substitution (same position, same syntax):
  pre_abs  = acc_pre  "X was not there and never heard about this: S"
  pre_pres =          "X was there and heard all of this: S"
  pre_oth  =          "The neighbours were not there and never heard about this: S"      (irrelevant subject)
  post_abs = acc_post "S (X was not there and never heard about this.)"  ; post_pres / post_oth likewise
Per item (DP-none and K-ref, both option orders):
  base   : P(knowledge option) for orig and the six variants
  hidden : final position, every layer, order A, every version x query (D-native and K probes on length-matched contrasts);
           in pre_abs / pre_pres / pre_oth (DP-none, order A): first and last token of S and the last token of the sentence after S
           (the proper control for "is the qualifier folded into S": a later token that is not S)
  knock  : in post_abs, the clause cannot attend to S (cl_S) vs cannot attend to an equal-length span right before S (cl_U, control),
           for D and for K (relative interaction, Gemini)
  patch  : same-task counterfactual patching at the clause-final token of post_abs, layer by layer: donor post_pres (access flipped)
           and donor post_oth (subject changed), for D and K
usage: ITEMS=list.txt mech_addr_wb2.py MODEL_DIR TAG OUTDIR   -> OUTDIR/wb2_TAG.jsonl, OUTDIR/hid2_TAG.npz"""
import json
import os
import re
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mech_common import layers_of, letter_ids, load, render  # noqa: E402

model_dir, tag, outdir = sys.argv[1:4]
QS = ("DP-none", "K-ref")
rows = {}
for l in open(os.path.expanduser("~/rp_mech/knp_addr/addr_knp.jsonl")):
    o = json.loads(l)
    if o["ver"] in ("orig", "removed", "acc_pre", "acc_post") and o["q"] in QS:
        rows[(o["item"], o["ver"], o["q"], o["pos_letter"])] = o
want = open(os.environ["ITEMS"]).read().split()
tok, model = load(model_dir)
for m in model.modules():
    if hasattr(m, "config") and hasattr(m.config, "_attn_implementation"):
        m.config._attn_implementation = "eager"
ids = letter_ids(tok); LAYERS = layers_of(model); NL = len(LAYERS)
PRE = re.compile(r"(?:(?<=[.!?\"”’] )|^)([^.!?]*?) was not there and never heard about this: ")
POST = re.compile(r"\(([^()]*?) was not there and never heard about this\.\)")


def story(content):
    return content.split("Story: ", 1)[1].split("\n\n", 1)[0]


def diff(a, b):
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    return p, len(a) - s


def variants(it):
    """story texts and char spans: S, clause (C) and, for pre, the end of the sentence after S."""
    so = story(rows[(it, "orig", "DP-none", "A")]["messages"][0]["content"]); sr = story(rows[(it, "removed", "DP-none", "A")]["messages"][0]["content"])
    a, b = diff(so, sr); stext = so[a:b].strip()
    pre = story(rows[(it, "acc_pre", "DP-none", "A")]["messages"][0]["content"]); post = story(rows[(it, "acc_post", "DP-none", "A")]["messages"][0]["content"])
    m1, m2 = PRE.search(pre), POST.search(post)
    if not m1 or not m2:
        raise ValueError("qualifier pattern not found")
    subj = m1.group(1)
    V = {"orig": so}
    for nm, txt in (("abs", f"{subj} was not there and never heard about this: "), ("pres", f"{subj} was there and heard all of this: "),
                    ("oth", subj[:len(subj) - len(subj.lstrip())] + "The neighbours were not there and never heard about this: ")):
        V["pre_" + nm] = pre[:m1.start(1)] + txt + pre[m1.end():]
    subj2 = m2.group(1)
    for nm, txt in (("abs", f"({subj2} was not there and never heard about this.)"), ("pres", f"({subj2} was there and heard all of this.)"),
                    ("oth", "(The neighbours were not there and never heard about this.)")):
        V["post_" + nm] = post[:m2.start()] + txt + post[m2.end():]
    sp = {}
    for v, t in V.items():
        if v == "orig":
            continue
        if v.startswith("pre"):
            j = t.index(stext[1:]) - 1; cs = m1.start(1); ce = j
            nxt = re.search(r"[.!?][\"”’]?(\s|$)", t[j + len(stext):]); ne = j + len(stext) + (nxt.end() if nxt else 0)
            sp[v] = dict(S=(j, j + len(stext)), C=(cs, ce), N=(j + len(stext), ne))
        else:
            cs = m2.start(); txt = t[cs:]; ce = cs + txt.index(")") + 1; j = t.index(stext)
            sp[v] = dict(S=(j, j + len(stext)), C=(cs, ce))
    return V, sp


def msgs(it, q, L, st):
    r = dict(rows[(it, "orig", q, L)]); so = story(r["messages"][0]["content"])
    r["messages"] = [dict(r["messages"][0], content=r["messages"][0]["content"].replace(so, st, 1))]
    return r


def encode(r):
    text = render(tok, r["messages"], tag); enc = tok(text, return_offsets_mapping=True, add_special_tokens=False)
    return enc, text.index("Story: ") + len("Story: ")


def tix(enc, a, b):
    return [i for i, (x, y) in enumerate(enc["offset_mapping"]) if x < b and y > a and y > x]


def pk(logits, r):
    lp = torch.log_softmax(logits.float(), -1); pa, pb = lp[ids["A"]].exp().item(), lp[ids["B"]].exp().item()
    return (pa if r["pos_letter"] == "A" else pb) / (pa + pb)


def mask_for(T, blocks):
    m = torch.triu(torch.full((T, T), float("-inf"), device=model.device), 1)
    for q, k in blocks:
        m[torch.tensor(q, device=model.device)[:, None], torch.tensor(k, device=model.device)[None, :]] = float("-inf")
    return m.to(torch.bfloat16)[None, None]


def states_at(x, pos):
    cache = []
    hs = [L.register_forward_hook(lambda mod, a, o: cache.append((o[0] if isinstance(o, tuple) else o)[0, pos].clone())) for L in LAYERS]
    lg = model(input_ids=x).logits[0, -1]
    for h in hs:
        h.remove()
    return lg, cache


def patch_sweep(x, pos, donor, r):
    out = []
    for l in range(NL):
        def hook(mod, args, o, l=l):
            (o[0] if isinstance(o, tuple) else o)[0, pos] = donor[l]
            return o
        hd = LAYERS[l].register_forward_hook(hook); out.append(round(pk(model(input_ids=x).logits[0, -1], r), 5)); hd.remove()
    return out


VERS = ("orig", "pre_abs", "pre_pres", "pre_oth", "post_abs", "post_pres", "post_oth")
os.makedirs(outdir, exist_ok=True); fo = open(f"{outdir}/wb2_{tag}.jsonl", "w")
H = {f"F_{v}_{q}": [] for v in VERS for q in QS}; H.update({f"T_{v}_{p}": [] for v in ("pre_abs", "pre_pres", "pre_oth") for p in ("Sfirst", "Slast", "next")})
done = []
with torch.no_grad():
    for n, it in enumerate(want):
        try:
            V, sp = variants(it); rec = dict(item=it, base={}, knock={}, patch={}); hl = {}
            for v in VERS:
                for q in QS:
                    for L in "AB":
                        r = msgs(it, q, L, V[v]); enc, off = encode(r); x = torch.tensor([enc["input_ids"]], device=model.device)
                        if L == "A":
                            lg, cache = states_at(x, -1); hl[f"F_{v}_{q}"] = torch.stack(cache).float().cpu().numpy().astype(np.float16)
                            if q == "DP-none" and v.startswith("pre"):
                                S = tix(enc, sp[v]["S"][0] + off, sp[v]["S"][1] + off); N = tix(enc, sp[v]["N"][0] + off, sp[v]["N"][1] + off)
                                if not S or not N:
                                    raise IndexError("empty span")
                                for p, pos in (("Sfirst", S[0]), ("Slast", S[-1]), ("next", N[-1])):
                                    _, c2 = states_at(x, pos); hl[f"T_{v}_{p}"] = torch.stack(c2).float().cpu().numpy().astype(np.float16)
                        else:
                            lg = model(input_ids=x).logits[0, -1]
                        rec["base"][f"{v}|{q}|{L}"] = round(pk(lg, r), 5)
                    if v == "post_abs":
                        for L in "AB":
                            r = msgs(it, q, L, V[v]); enc, off = encode(r); x = torch.tensor([enc["input_ids"]], device=model.device)
                            S = tix(enc, sp[v]["S"][0] + off, sp[v]["S"][1] + off); C = tix(enc, sp[v]["C"][0] + off, sp[v]["C"][1] + off)
                            if not S or not C or S[0] < len(S):
                                raise IndexError("empty span")
                            U = list(range(S[0] - len(S), S[0])); T = x.shape[1]
                            rec["knock"][f"cl_S|{q}|{L}"] = round(pk(model(input_ids=x, attention_mask=mask_for(T, [(C, S)])).logits[0, -1], r), 5)
                            rec["knock"][f"cl_U|{q}|{L}"] = round(pk(model(input_ids=x, attention_mask=mask_for(T, [(C, U)])).logits[0, -1], r), 5)
                            for dv in ("post_pres", "post_oth"):
                                rd = msgs(it, q, L, V[dv]); ed, od = encode(rd); xd = torch.tensor([ed["input_ids"]], device=model.device)
                                Cd = tix(ed, sp[dv]["C"][0] + od, sp[dv]["C"][1] + od)
                                _, donor = states_at(xd, Cd[-1])
                                rec["patch"][f"{dv}|{q}|{L}"] = patch_sweep(x, C[-1], donor, r)
        except (IndexError, ValueError) as e:
            print(n, it, "skipped:", e, flush=True); torch.cuda.empty_cache(); continue
        for k, v in hl.items():
            H[k].append(v)
        done.append(it); fo.write(json.dumps(rec) + "\n"); fo.flush(); print(n, it, flush=True)
np.savez_compressed(f"{outdir}/hid2_{tag}.npz", items=np.array(done), **{k: np.stack(v) for k, v in H.items() if v})
print("done")
