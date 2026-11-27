"""EC-probe (METHOD_PROTOCOL.md v2, section 4): read "does X know this segment?" from the model's own hidden state at
each segment's last token, with a linear probe trained on the MV train split (gold: the segment carries an event X does
not know).  The character is named before the story so that every segment token can condition on X.

stages
  extract MODEL TAG SPLIT : hidden states at segment-end tokens, a fixed set of layers -> ~/rp_mech/method/probe/h_TAG_SPLIT.npz
  fit TAG                 : logistic probe per layer on train, accuracy / recall / false deletion on dev, by segment type;
                            writes the dev judge file for the best layer (chosen on dev) -> ~/rp_mech/method/dev/runs/judge_probe_TAG.jsonl
                            (format of the scoring judges: lpA = log P(knows), so `method_mv.py ec dev probe_TAG` works)
usage: method_probe.py extract MODEL TAG SPLIT | fit TAG"""
import json
import math
import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_mv import NOKNOW  # noqa: E402

MV = os.path.expanduser("~/rp_mech/mv")
OUT = os.path.expanduser("~/rp_mech/method/probe")
os.makedirs(OUT, exist_ok=True)
SP = json.load(open(f"{MV}/mv_split.json"))["stories"]


def units(split):
    for l in open(f"{MV}/mv_clean.jsonl"):
        s = json.loads(l)
        if SP[s["id"]] != split:
            continue
        for c in sorted({q["character"] for q in s["probes"]}):
            unk = {e["eid"] for e in s["events"] if e["access"][c]["route"] in NOKNOW}
            # label per segment: 0 = carries an event c does not know (delete), 1 = carries only known events, 2 = background
            lab = [0 if set(g.get("carries", [])) & unk else (1 if g.get("carries") else 2) for g in s["segments"]]
            yield s, c, lab


stage = sys.argv[1]
if stage == "extract":
    from mech_common import layers_of, load, render
    model_dir, tag, split = sys.argv[2:5]
    tok, model = load(model_dir)
    NL = len(layers_of(model)); LAY = sorted({int(NL * f) for f in (.25, .4, .5, .6, .7, .8, .9)} | {NL - 1})
    H, Y, IDS = {l: [] for l in LAY}, [], []
    with torch.no_grad():
        for s, c, lab in units(split):
            story = ""; ends = []
            for g in s["segments"]:
                story += ("" if not story else " ") + g["text"]; ends.append(len(story))
            body = f"The following story is about what {c} does and does not know.\n\nStory: {story}"
            text = render(tok, [{"role": "user", "content": body}], tag)
            off = text.index(story)
            enc = tok(text, return_offsets_mapping=True, add_special_tokens=False)
            om = enc["offset_mapping"]
            pos = [max(i for i, (a, b) in enumerate(om) if b <= off + e and b > a) for e in ends]
            o = model(input_ids=torch.tensor([enc["input_ids"]], device=model.device), output_hidden_states=True)
            for l in LAY:
                H[l].append(o.hidden_states[l + 1][0, pos].float().cpu().numpy().astype(np.float16))
            Y += lab; IDS += [f"{s['id']}|{c}|{g['sid']}" for g in s["segments"]]
            del o
    np.savez_compressed(f"{OUT}/h_{tag}_{split}.npz", layers=np.array(LAY), y=np.array(Y), ids=np.array(IDS),
                        **{f"L{l}": np.concatenate(H[l]) for l in LAY})
    print("wrote", len(Y), "segments, layers", LAY)

elif stage == "fit":
    tag = sys.argv[2]
    tr, dv = np.load(f"{OUT}/h_{tag}_train.npz"), np.load(f"{OUT}/h_{tag}_dev.npz")
    ytr, ydv = (tr["y"] != 0).astype(np.float32), dv["y"]  # 1 = keep (character knows or background)
    best = None
    for l in tr["layers"]:
        X = torch.tensor(tr[f"L{l}"].astype(np.float32)).cuda(); Xd = torch.tensor(dv[f"L{l}"].astype(np.float32)).cuda()
        ok = torch.isfinite(X).all(0) & torch.isfinite(Xd).all(0); X, Xd = X[:, ok], Xd[:, ok]
        mu, sd = X.mean(0), X.std(0) + 1e-4; X, Xd = (X - mu) / sd, (Xd - mu) / sd
        y = torch.tensor(ytr).cuda()
        pw = (1 - y).sum() / y.sum()  # balance the rare "delete" class
        w = torch.zeros(X.shape[1], device="cuda", requires_grad=True); b = torch.zeros(1, device="cuda", requires_grad=True)
        opt = torch.optim.LBFGS([w, b], max_iter=200, line_search_fn="strong_wolfe")

        def closure():
            opt.zero_grad()
            z = X @ w + b
            loss = torch.nn.functional.binary_cross_entropy_with_logits(z, y, weight=torch.where(y == 0, 1.0, pw)) + 1e-2 * (w ** 2).sum() / len(y) * 100
            loss.backward(); return loss
        opt.step(closure)
        with torch.no_grad():
            p = torch.sigmoid(Xd @ w + b).cpu().numpy()
        keep = p >= .5
        rec = np.mean(~keep[ydv == 0]); fd_known = np.mean(~keep[ydv == 1]); fd_bg = np.mean(~keep[ydv == 2])
        bal = (rec + 1 - (fd_known * (ydv == 1).sum() + fd_bg * (ydv == 2).sum()) / (ydv != 0).sum()) / 2
        print(f"{tag} L{l:2d}: delete-recall {rec:.2f}  false-delete known-secret {fd_known:.2f}  background {fd_bg:.2f}  balanced acc {bal:.3f}")
        if best is None or bal > best[0]:
            best = (bal, l, p)
    bal, l, p = best
    with open(os.path.expanduser(f"~/rp_mech/method/dev/runs/judge_probe_{tag}.jsonl"), "w") as f:
        for i, pp in zip(dv["ids"], p):
            pp = float(np.clip(pp, 1e-6, 1 - 1e-6))
            f.write(json.dumps(dict(id=str(i), lpA=math.log(pp), lpB=math.log(1 - pp))) + "\n")
    print(f"best layer {l} (balanced acc {bal:.3f}) -> judge_probe_{tag}.jsonl")
