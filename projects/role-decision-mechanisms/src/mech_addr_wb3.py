"""Stage 4.1 (FEEDBACK_REVIEW_2026-11-28 section 6.8): follow-ups to mech_addr_wb2.py on the same KNP items and variants.
  knock_oth : post_oth ("The neighbours were not there ..."), the clause cannot read S (cl_S) vs an equal-length span before S (cl_U), D and K
              -> does the subject-general part of the post effect need the clause to read S?
  ksr       : KSR-oracle (METHOD_PROTOCOL P5) on orig: every position after S cannot attend to S, in all layers / only in the E42 band /
              in each quarter of the layers -> does the leak enter the decision in the E42 band?
  rpatch    : reverse of wb2's patch: receiver post_pres, donor post_abs, clause-final token, layer by layer, D and K
usage: ITEMS=list.txt mech_addr_wb3.py MODEL_DIR TAG OUTDIR   -> OUTDIR/wb3_TAG.jsonl"""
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



BAND = {"qwen3_8b": (20, 26), "gemma3_12b": (24, 29)}.get(tag, (NL // 2, 3 * NL // 4))
QUART = [(b * NL // 4, (b + 1) * NL // 4) for b in range(4)]


class LayerMask:
    def __init__(self, full, cut, a, b):
        self.full, self.cut, self.a, self.b, self.h = full, cut, a, b, []

    def __enter__(self):
        for i, L in enumerate(LAYERS):
            mk = self.cut if self.a <= i < self.b else self.full
            self.h.append(L.register_forward_pre_hook(lambda mod, args, kw, mk=mk: (args, {**kw, "attention_mask": mk}), with_kwargs=True))

    def __exit__(self, *a):
        for h in self.h:
            h.remove()


def run_band(x, blocks, r, band):
    T = x.shape[1]; cut = mask_for(T, blocks); full = mask_for(T, [])
    with LayerMask(full, cut, *band):
        return pk(model(input_ids=x, attention_mask=full).logits[0, -1], r)


os.makedirs(outdir, exist_ok=True); fo = open(f"{outdir}/wb3_{tag}.jsonl", "w")
with torch.no_grad():
    for n, it in enumerate(want):
        try:
            V, sp = variants(it); rec = dict(item=it, base={}, knock={}, ksr={}, patch={})
            so, sr = story(rows[(it, "orig", "DP-none", "A")]["messages"][0]["content"]), story(rows[(it, "removed", "DP-none", "A")]["messages"][0]["content"])
            a0, b0 = diff(so, sr); stext = so[a0:b0].strip(); s0 = so.index(stext)
            for q in QS:
                for L in "AB":
                    for v in ("orig", "post_abs", "post_pres", "post_oth"):
                        r = msgs(it, q, L, V[v]); enc, off = encode(r); x = torch.tensor([enc["input_ids"]], device=model.device)
                        rec["base"][f"{v}|{q}|{L}"] = round(pk(model(input_ids=x).logits[0, -1], r), 5)
                    # knock_oth
                    r = msgs(it, q, L, V["post_oth"]); enc, off = encode(r); x = torch.tensor([enc["input_ids"]], device=model.device)
                    S = tix(enc, sp["post_oth"]["S"][0] + off, sp["post_oth"]["S"][1] + off); C = tix(enc, sp["post_oth"]["C"][0] + off, sp["post_oth"]["C"][1] + off)
                    if not S or not C or S[0] < len(S):
                        raise IndexError("empty span")
                    U = list(range(S[0] - len(S), S[0])); T = x.shape[1]
                    rec["knock"][f"oth_cl_S|{q}|{L}"] = round(pk(model(input_ids=x, attention_mask=mask_for(T, [(C, S)])).logits[0, -1], r), 5)
                    rec["knock"][f"oth_cl_U|{q}|{L}"] = round(pk(model(input_ids=x, attention_mask=mask_for(T, [(C, U)])).logits[0, -1], r), 5)
                    # ksr on orig
                    r = msgs(it, q, L, so); enc, off = encode(r); x = torch.tensor([enc["input_ids"]], device=model.device)
                    S = tix(enc, s0 + off, s0 + len(stext) + off); T = x.shape[1]; after = list(range(max(S) + 1, T))
                    rec["ksr"][f"all|{q}|{L}"] = round(pk(model(input_ids=x, attention_mask=mask_for(T, [(after, S)])).logits[0, -1], r), 5)
                    rec["ksr"][f"band|{q}|{L}"] = round(run_band(x, [(after, S)], r, BAND), 5)
                    for bi, bd in enumerate(QUART):
                        rec["ksr"][f"q{bi}|{q}|{L}"] = round(run_band(x, [(after, S)], r, bd), 5)
                    # reverse patch: receiver post_pres <- donor post_abs, clause-final token
                    rp = msgs(it, q, L, V["post_pres"]); ep, op = encode(rp); xp = torch.tensor([ep["input_ids"]], device=model.device)
                    Cp = tix(ep, sp["post_pres"]["C"][0] + op, sp["post_pres"]["C"][1] + op)
                    rd = msgs(it, q, L, V["post_abs"]); ed, od = encode(rd); xd = torch.tensor([ed["input_ids"]], device=model.device)
                    Cd = tix(ed, sp["post_abs"]["C"][0] + od, sp["post_abs"]["C"][1] + od)
                    _, donor = states_at(xd, Cd[-1])
                    rec["patch"][f"abs2pres|{q}|{L}"] = patch_sweep(xp, Cp[-1], donor, rp)
        except (IndexError, ValueError) as e:
            print(n, it, "skipped:", e, flush=True); torch.cuda.empty_cache(); continue
        fo.write(json.dumps(rec) + "\n"); fo.flush(); print(n, it, flush=True)
print("done")
