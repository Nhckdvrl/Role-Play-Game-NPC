"""DAS frame router (dev): does a low-rank "belief frame" subspace, learned on belief-vs-reality questions, make a
DECISION read the role's frame when transplanted?

Data: dev belief/reality K prompts (12 trust families; build_reality_k.py) and dev decision prompts (s2 EU wording 0,
same families). Families split in two halves: train the subspace on half A, evaluate on half B.
Interchange at the final position of layer L (output of decoder layer L):
    h_base <- h_base + R R^T (h_src - h_base)      R: d x k orthonormal (QR of a free matrix)
Training (router-style, cross-item so that the subspace carries the frame, not the answer value):
    base = REALITY prompt of item i, source = BELIEF prompt of a different item j (same half, random),
    target = the model's own BELIEF answer distribution on item i (A/B), loss = cross-entropy to that distribution.
Evaluation on half B:
    (1) K: patched reality prompts -> sens by owner (should move toward the belief pattern: other/world -> ~0, self kept)
    (2) transfer: patched DECISION prompts (source = belief prompt of another item) -> sens by owner
    Both against a random orthonormal subspace of the same rank.
usage: mech_das_frame.py MODEL TAG LAYER RANK OUT.jsonl
"""
import json
import random
import sys

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from mech_common import layers_of, letter_ids, render

model_dir, tag, L, K, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
kw = {"fix_mistral_regex": True} if "mistral" in model_dir.lower() else {}
tok = AutoTokenizer.from_pretrained(model_dir, **kw)
model = AutoModelForCausalLM.from_pretrained(model_dir, dtype=torch.bfloat16, device_map="cuda:0")
model.eval()
for p in model.parameters():
    p.requires_grad_(False)
layers = layers_of(model)
ids = letter_ids(tok); AB = [ids["A"], ids["B"]]
rng = random.Random(0)

K_rows = [json.loads(l) for l in open("/home/xiang/rp_mech/reality/prompts.jsonl")]
fams = sorted({r["family"] for r in K_rows})
half = {f: i % 2 for i, f in enumerate(fams)}
base_id = lambda r: r["id"].rsplit("|", 1)[0]
pairs = {}
for r in K_rows:
    pairs.setdefault(base_id(r), {})[r["frame"]] = r
pairs = [p for p in pairs.values() if len(p) == 2 and p["belief"]["owner"] in ("self", "other", "world")]
D_rows = [r for r in map(json.loads, open("/home/xiang/rp_mech/s2/data/prompts.jsonl"))
          if r["mode"] == "EU" and r["para"] == 0 and r["family"] in half and r["owner"] in ("self", "other", "world") and r.get("iv", "plain") == "plain"]

state = {"src": None, "R": None}


def hook(mod, args, output):
    if state["src"] is None:
        return None
    h = output[0] if isinstance(output, tuple) else output
    R = state["R"].to(h.dtype)
    hb = h[:, -1]
    delta = (state["src"].to(h.dtype) - hb) @ R @ R.T
    h = h.clone(); h[:, -1] = hb + delta
    return (h,) + tuple(output[1:]) if isinstance(output, tuple) else h


layers[L].register_forward_hook(hook)


def enc(r):
    return tok(render(tok, r["messages"], tag), return_tensors="pt", add_special_tokens=False).to(model.device)


@torch.no_grad()
def final_state(r):
    cap = {}
    hd = layers[L].register_forward_hook(lambda m, a, o: cap.__setitem__("h", (o[0] if isinstance(o, tuple) else o)[:, -1].float()))
    lg = model(**enc(r)).logits[0, -1].float()
    hd.remove()
    return cap["h"][0], torch.softmax(lg[AB], 0)


print("caching states", flush=True)
cache = {}
for p in pairs:
    for fr in ("belief", "reality"):
        cache[p[fr]["id"]] = final_state(p[fr])
train = [p for p in pairs if half[p["belief"]["family"]] == 0]
test = [p for p in pairs if half[p["belief"]["family"]] == 1]
d = cache[train[0]["belief"]["id"]][0].shape[0]
W = torch.nn.Parameter(torch.randn(d, K, device=model.device) * 0.02)
opt = torch.optim.Adam([W], lr=2e-3)
for epoch in range(3):
    rng.shuffle(train); tot = 0.0
    for p in train:
        j = rng.choice([q for q in train if q is not p])
        R, _ = torch.linalg.qr(W)
        state.update(src=cache[j["belief"]["id"]][0], R=R)
        lg = model(**enc(p["reality"])).logits[0, -1].float()
        state["src"] = None
        target = cache[p["belief"]["id"]][1]
        loss = -(target * torch.log_softmax(lg[AB], 0)).sum()
        opt.zero_grad(); loss.backward(); opt.step(); tot += float(loss)
    print(f"epoch {epoch} loss {tot / len(train):.4f}", flush=True)
R_learn, _ = torch.linalg.qr(W.detach())
R_rand, _ = torch.linalg.qr(torch.randn(d, K, device=model.device))


@torch.no_grad()
def patched_ld(r, src_state, R):
    state.update(src=src_state, R=R)
    lg = model(**enc(r)).logits[0, -1].float()
    state["src"] = None
    pos, neg = (ids["A"], ids["B"]) if r["pos_letter"] == "A" else (ids["B"], ids["A"])
    return float(lg[pos] - lg[neg])


with open(out, "w") as fo:
    for p in test:
        j = rng.choice([q for q in test if q is not p])
        r = p["reality"]; src = cache[j["belief"]["id"]][0]
        rec = {k: r[k] for k in ("family", "owner", "form", "valence", "pos_letter", "conv")} | {"task": "K"}
        with torch.no_grad():
            lg = model(**enc(r)).logits[0, -1].float()
            pos, neg = (ids["A"], ids["B"]) if r["pos_letter"] == "A" else (ids["B"], ids["A"])
            rec["reality"] = float(lg[pos] - lg[neg])
            lgb = model(**enc(p["belief"])).logits[0, -1].float()
            rec["belief"] = float(lgb[pos] - lgb[neg])
        rec["patched"] = patched_ld(r, src, R_learn); rec["random"] = patched_ld(r, src, R_rand)
        fo.write(json.dumps(rec) + "\n")
    test_fams = {p["belief"]["family"] for p in test}
    for r in D_rows:
        if r["family"] not in test_fams:
            continue
        j = rng.choice(test)
        src = cache[j["belief"]["id"]][0]
        rec = {k: r[k] for k in ("family", "owner", "form", "valence", "pos_letter", "conv")} | {"task": "decision"}
        with torch.no_grad():
            lg = model(**enc(r)).logits[0, -1].float()
            pos, neg = (ids["A"], ids["B"]) if r["pos_letter"] == "A" else (ids["B"], ids["A"])
            rec["plain"] = float(lg[pos] - lg[neg])
        rec["patched"] = patched_ld(r, src, R_learn); rec["random"] = patched_ld(r, src, R_rand)
        fo.write(json.dumps(rec) + "\n")
print("done")
