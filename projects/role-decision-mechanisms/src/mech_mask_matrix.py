"""Package B1 extension (FEEDBACK_REVIEW_2026-11-28b section 7, step 1): role-conditioned readout masking on the controlled sets.

For every 'full' D prompt of the dev split, the hidden span of the played role's unknown fact is the text that the role's clean
view removes (char diff full vs view: the hidden event sentence, plus "R watched H do it." in the explicit writing).  Four scores:
  full      : unchanged
  view      : the clean view (external deletion)
  mask      : question / answer positions cannot attend to the span, all layers (story tokens after the span still read it,
              i.e. what a shared, already-prefilled KV cache allows)
  mask_q1   : the same mask only in the second quarter of the layers
Each prompt has both facts asked, so the known fact's decision under the unknown fact's mask measures retention of legitimate use.
usage: mech_mask_matrix.py MODEL_DIR TAG SET OUT   SET = matrix2 (2-option rows) | matrix3r ; env MODES=P,EU"""
import json
import os
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mech_common import layers_of, letter_ids, load, render  # noqa: E402

model_dir, tag, SET, out = sys.argv[1:5]
MODES = os.environ.get("MODES", "P,EU").split(",")
ORDERS = os.environ.get("ORDERS", "0,1").split(",")   # option orders to score (last char of the id)
HYBRID = bool(os.environ.get("HYBRID"))  # Qwen3.5-style hybrid: the mask applies to full-attention layers only; no layer-quarter run
rows = {}
for l in open(os.path.expanduser(f"~/rp_mech/{SET}/{os.environ.get('SPLIT', 'dev')}.jsonl")):
    o = json.loads(l); rows[o["id"]] = o
tok, model = load(model_dir)
for m in model.modules():
    if hasattr(m, "config") and hasattr(m.config, "_attn_implementation"):
        m.config._attn_implementation = "eager"
ids = letter_ids(tok); LAYERS = layers_of(model); NL = len(LAYERS); Q1 = (NL // 4, NL // 2)


def diff(a, b):
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    return p, len(a) - s


def mask_for(T, q, k):
    m = torch.triu(torch.full((T, T), float("-inf"), device=model.device), 1)
    if q and k:
        m[torch.tensor(q, device=model.device)[:, None], torch.tensor(k, device=model.device)[None, :]] = float("-inf")
    return m.to(torch.bfloat16)[None, None]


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


def pA(x, mask=None):
    if mask is not None and HYBRID:
        mask = {"full_attention": mask, "linear_attention": None}
    lg = model(input_ids=x, attention_mask=mask).logits[0, -1] if mask is not None else model(input_ids=x).logits[0, -1]
    lp = torch.log_softmax(lg.float(), -1); a, b = lp[ids["A"]].exp().item(), lp[ids["B"]].exp().item()
    return round(a / (a + b), 5)


def is_full(i):
    f = i.split("|")
    if SET == "matrix2":
        return f[5] == "full" and f[8].startswith("2o") and f[7] in MODES and f[8][-1] in ORDERS
    return f[4] == "full" and f[6] in MODES and f[7] in ORDERS


os.makedirs(os.path.dirname(out), exist_ok=True); fo = open(out, "w"); n = 0
with torch.no_grad():
    for i, o in rows.items():
        if not is_full(i):
            continue
        vi = i.replace("|full|", "|view|", 1); c = o["messages"][0]["content"]; cv = rows[vi]["messages"][0]["content"]
        a, b = diff(c, cv)
        text = render(tok, o["messages"], tag); base = text.index(c[:200]); qs = base + c.index("\n\nQuestion")
        enc = tok(text, return_offsets_mapping=True, add_special_tokens=False); off = enc["offset_mapping"]
        span = [t for t, (x, y) in enumerate(off) if y > x and x < base + b and y > base + a]
        ro = [t for t, (x, y) in enumerate(off) if x >= qs]
        x = torch.tensor([enc["input_ids"]], device=model.device); T = x.shape[1]
        xv = torch.tensor([tok(render(tok, rows[vi]["messages"], tag), add_special_tokens=False)["input_ids"]], device=model.device)
        full = mask_for(T, [], []); cut = mask_for(T, ro, span)
        rec = dict(id=i, full=pA(x), view=pA(xv), mask=pA(x, cut))
        if not HYBRID:
            with LayerMask(full, cut, *Q1):
                rec["mask_q1"] = pA(x, full)
        else:
            rec["mask_q1"] = rec["mask"]
        fo.write(json.dumps(rec) + "\n"); n += 1
        if n % 500 == 0:
            fo.flush(); print(n, flush=True)
print("done", n)
