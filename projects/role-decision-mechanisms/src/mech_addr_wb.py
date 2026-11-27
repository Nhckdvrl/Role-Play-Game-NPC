"""E42: white-box part of mechanism study A (MECH_A_PROTOCOL.md section 5), on the KNP access-qualifier stimuli
(~/rp_mech/knp_addr/addr_knp.jsonl; versions orig / removed / acc_pre / acc_post; queries DP-none, DP-verb, K-ref; both
option orders).  Per item:

  base   : P(knowledge option) for every (version, query, order); hidden states (all layers) at the last token of S
           (orig, acc_pre; for the probe "is S's representation qualified?") and at the final position (order A only).
  knock  : causal attention knockouts, all layers (and quarter-layer bands for the E28 replication), DP-none unless noted
           post_cl_S   : in acc_post, clause tokens cannot attend to S          (H-recent: post loses its effect)
           post_late   : in acc_post, every position after the clause cannot attend to it   (E28 replication) + bands
           pre_S_cl    : in acc_pre, S tokens cannot attend to the clause       (removes S-folded qualifier)
           pre_late    : in acc_pre, every position after S cannot attend to the clause (qualifier only via S)
           verb_qS_cl  : acc_pre + DP-verb, the quoted S in the question cannot attend to the narrative clause
  patch  : residual at the final position, layer by layer
           post2pre    : acc_post DP-none -> acc_pre DP-none (where does the post qualifier enter the decision)
           verb2none   : acc_pre DP-verb -> acc_pre DP-none (does addressing act through the answer-position state)
usage: [ITEMS=list.txt] mech_addr_wb.py MODEL_DIR TAG OUTDIR [N_ITEMS]   -> OUTDIR/wb_TAG.jsonl, OUTDIR/hid_TAG.npz"""
import json
import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mech_common import layers_of, letter_ids, load, render  # noqa: E402

model_dir, tag, outdir = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 150
VERS = ("orig", "removed", "acc_pre", "acc_post")
QS = ("DP-none", "DP-verb", "K-ref")
rows = {}
for l in open(os.path.expanduser("~/rp_mech/knp_addr/addr_knp.jsonl")):
    o = json.loads(l)
    if o["ver"] in VERS and o["q"] in QS:
        rows[(o["item"], o["ver"], o["q"], o["pos_letter"])] = o
items = sorted({k[0] for k in rows}, key=lambda s: (s.split("_")[0], int(s.split("_")[1])))
items = [i for i in items if all((i, v, q, L) in rows for v in VERS for q in QS for L in "AB")]


tok, model = load(model_dir)
for m in model.modules():
    if hasattr(m, "config") and hasattr(m.config, "_attn_implementation"):
        m.config._attn_implementation = "eager"
ids = letter_ids(tok)
LAYERS = layers_of(model); NL = len(LAYERS)
BANDS = [(b * NL // 4, (b + 1) * NL // 4) for b in range(4)]


def story(content):
    return content.split("Story: ", 1)[1].split("\n\n", 1)[0]


def diff(a, b):
    """span in a that differs from b (common prefix / suffix removed)."""
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    return p, len(a) - s


def spans(it):
    """character spans inside the story text of each version: S, clause."""
    so, sr = story(rows[(it, "orig", "DP-none", "A")]["messages"][0]["content"]), story(rows[(it, "removed", "DP-none", "A")]["messages"][0]["content"])
    S = diff(so, sr); stext = so[S[0]:S[1]].strip(); S = (so.index(stext), so.index(stext) + len(stext))
    sp = {"orig": dict(S=S)}
    pre = story(rows[(it, "acc_pre", "DP-none", "A")]["messages"][0]["content"])
    j = pre.index(stext[1:]) - 1
    sp["acc_pre"] = dict(S=(j, j + len(stext)), clause=(diff(pre, so)[0], j))
    post = story(rows[(it, "acc_post", "DP-none", "A")]["messages"][0]["content"])
    sp["acc_post"] = dict(S=S, clause=diff(post, so))
    return sp, stext


def encode(r):
    text = render(tok, r["messages"], tag)
    enc = tok(text, return_offsets_mapping=True, add_special_tokens=False)
    off = text.index("Story: ") + len("Story: ")
    return text, enc, off


def tix(enc, a, b):
    return [i for i, (x, y) in enumerate(enc["offset_mapping"]) if x < b and y > a and y > x]


def pk(logits, r):
    lp = torch.log_softmax(logits.float(), -1)
    pa, pb = lp[ids["A"]].exp().item(), lp[ids["B"]].exp().item()
    return (pa if r["pos_letter"] == "A" else pb) / (pa + pb)


def mask_for(T, blocks, layers=None):
    """blocks: list of (query positions, key positions) to cut.  Returns a 4D additive mask."""
    m = torch.triu(torch.full((T, T), float("-inf"), device=model.device), 1)
    for q, k in blocks:
        qi = torch.tensor(q, device=model.device)[:, None]; ki = torch.tensor(k, device=model.device)[None, :]
        m[qi, ki] = float("-inf")
    return m.to(torch.bfloat16)[None, None]


class LayerMask:
    """apply a knockout mask only in layers [a, b): pre-hook swaps the attention_mask kwarg."""

    def __init__(self, full, cut, a, b):
        self.full, self.cut, self.a, self.b, self.h = full, cut, a, b, []

    def __enter__(self):
        for i, L in enumerate(LAYERS):
            mk = self.cut if self.a <= i < self.b else self.full
            self.h.append(L.register_forward_pre_hook(lambda mod, args, kw, mk=mk: (args, {**kw, "attention_mask": mk}), with_kwargs=True))

    def __exit__(self, *a):
        for h in self.h:
            h.remove()


def run_knock(input_ids, blocks, r, band=None):
    T = input_ids.shape[1]
    cut = mask_for(T, blocks)
    if band is None:
        return pk(model(input_ids=input_ids, attention_mask=cut).logits[0, -1], r)
    full = mask_for(T, [])
    with LayerMask(full, cut, *band):
        return pk(model(input_ids=input_ids, attention_mask=full).logits[0, -1], r)


def patch_run(input_ids, donor, r):
    """donor: list of final-position outputs per layer; patch layer l only, for every l."""
    out = []
    for l in range(NL):
        def hook(mod, args, o, l=l):
            h = o[0] if isinstance(o, tuple) else o
            h[0, -1] = donor[l]
            return o
        hd = LAYERS[l].register_forward_hook(hook)
        out.append(round(pk(model(input_ids=input_ids).logits[0, -1], r), 5)); hd.remove()
    return out


def final_states(input_ids):
    cache = []
    hs = [L.register_forward_hook(lambda mod, a, o: cache.append((o[0] if isinstance(o, tuple) else o)[0, -1].clone())) for L in LAYERS]
    lg = model(input_ids=input_ids).logits[0, -1]
    for h in hs:
        h.remove()
    return lg, cache


def spans_ok(it):
    try:
        spans(it); return True
    except ValueError:  # orig/removed diff wider than S (similar neighbouring text): 4 of 494 KNP items
        return False


items = [i for i in items if spans_ok(i)]
if os.environ.get("ITEMS"):  # explicit item list (e.g. the remaining leak-sensitive items from the E41 behavioural run)
    want = set(open(os.environ["ITEMS"]).read().split()); items = [i for i in items if i in want][:N]
else:
    items = items[::max(1, len(items) // N)][:N]
os.makedirs(outdir, exist_ok=True)
fo = open(f"{outdir}/wb_{tag}.jsonl", "w")
done_items = []
H = {"S_orig": [], "S_pre": [], "S_ctrl_orig": [], "S_ctrl_pre": []}
H.update({f"F_{v}_{q}": [] for v in ("orig", "acc_pre", "acc_post", "removed") for q in QS})
with torch.no_grad():
    # sanity: explicit causal 4D mask == default
    r0 = rows[(items[0], "orig", "DP-none", "A")]; _, e0, _ = encode(r0); x0 = torch.tensor([e0["input_ids"]], device=model.device)
    a, b = pk(model(input_ids=x0).logits[0, -1], r0), run_knock(x0, [], r0)
    print("mask sanity", a, b, flush=True); assert abs(a - b) < 2e-2, "4D mask path differs from default"
    for n, it in enumerate(items):
        try:
            sp, stext = spans(it)
            rec = dict(item=it, base={}, knock={}, patch={}); hl = {}
            for v in VERS:
                for q in QS:
                    for L in "AB":
                        r = rows[(it, v, q, L)]; text, enc, off = encode(r)
                        x = torch.tensor([enc["input_ids"]], device=model.device)
                        if L == "A" or (v in ("orig", "acc_pre") and q == "DP-none"):
                            o = model(input_ids=x, output_hidden_states=True)
                            p = pk(o.logits[0, -1], r)
                            if L == "A":
                                hl[f"F_{v}_{q}"] = (torch.stack([h[0, -1] for h in o.hidden_states[1:]]).float().cpu().numpy().astype(np.float16))
                                if v in ("orig", "acc_pre") and q == "DP-none":
                                    s0, s1 = sp[v]["S"]; St = tix(enc, s0 + off, s1 + off)
                                    c = tix(enc, off, off + max(1, sp["orig"]["S"][0] - 1)) or [St[0] - 1]  # last token before S/clause region
                                    key = "pre" if v == "acc_pre" else "orig"
                                    hl[f"S_{key}"] = (torch.stack([h[0, St[-1]] for h in o.hidden_states[1:]]).float().cpu().numpy().astype(np.float16))
                                    hl[f"S_ctrl_{key}"] = (torch.stack([h[0, c[-1]] for h in o.hidden_states[1:]]).float().cpu().numpy().astype(np.float16))
                            del o
                        else:
                            p = pk(model(input_ids=x).logits[0, -1], r)
                        rec["base"][f"{v}|{q}|{L}"] = round(p, 5)
            for L in "AB":
                # knockouts
                r = rows[(it, "acc_post", "DP-none", L)]; _, enc, off = encode(r); x = torch.tensor([enc["input_ids"]], device=model.device)
                S = tix(enc, sp["acc_post"]["S"][0] + off, sp["acc_post"]["S"][1] + off)
                C = tix(enc, sp["acc_post"]["clause"][0] + off, sp["acc_post"]["clause"][1] + off)
                T = x.shape[1]; after = list(range(max(C) + 1, T))
                rec["knock"][f"post_cl_S|{L}"] = round(run_knock(x, [(C, S)], r), 5)
                rec["knock"][f"post_late|{L}"] = round(run_knock(x, [(after, C)], r), 5)
                for bi, band in enumerate(BANDS):
                    rec["knock"][f"post_late_b{bi}|{L}"] = round(run_knock(x, [(after, C)], r, band), 5)
                post_ids = x
                r = rows[(it, "acc_pre", "DP-none", L)]; _, enc, off = encode(r); x = torch.tensor([enc["input_ids"]], device=model.device)
                S = tix(enc, sp["acc_pre"]["S"][0] + off, sp["acc_pre"]["S"][1] + off)
                C = tix(enc, sp["acc_pre"]["clause"][0] + off, sp["acc_pre"]["clause"][1] + off)
                C = [c for c in C if c not in S]; T = x.shape[1]
                rec["knock"][f"pre_S_cl|{L}"] = round(run_knock(x, [(S, C)], r), 5)
                rec["knock"][f"pre_late|{L}"] = round(run_knock(x, [(list(range(max(S) + 1, T)), C)], r), 5)
                pre_ids, pre_r = x, r
                rv = rows[(it, "acc_pre", "DP-verb", L)]; text, enc, off = encode(rv); xv = torch.tensor([enc["input_ids"]], device=model.device)
                Cv = tix(enc, sp["acc_pre"]["clause"][0] + off, sp["acc_pre"]["clause"][1] + off)
                Sv = tix(enc, sp["acc_pre"]["S"][0] + off, sp["acc_pre"]["S"][1] + off); Cv = [c for c in Cv if c not in Sv]
                qs = text.index("The story mentions: \""); Qs = tix(enc, qs, qs + len("The story mentions: \"") + len(stext))
                rec["knock"][f"verb_qS_cl|{L}"] = round(run_knock(xv, [(Qs, Cv)], rv), 5)
                # patching
                _, donor = final_states(post_ids)
                rec["patch"][f"post2pre|{L}"] = patch_run(pre_ids, donor, pre_r)
                _, donor = final_states(xv)
                rec["patch"][f"verb2none|{L}"] = patch_run(pre_ids, donor, pre_r)
            if not all(len(x) for x in (S, C)):
                raise IndexError("empty span")
        except (IndexError, ValueError) as e:  # a span that maps to no tokens: skip the whole item
            print(n, it, "skipped:", e, flush=True); torch.cuda.empty_cache(); continue
        for k, v in hl.items():
            H[k].append(v)
        done_items.append(it)
        fo.write(json.dumps(rec) + "\n"); fo.flush()
        print(n, it, flush=True)
np.savez_compressed(f"{outdir}/hid_{tag}.npz", items=np.array(done_items), **{k: np.stack(v) for k, v in H.items()})
print("done")
