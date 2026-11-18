"""E16: does the decision even attend to an explicit access clause?  (KNP, E14 prompts; mechanism for E14's behaviour)
For the "never" and "saw" versions of E14, K and decision prompts (one option order), record at the final prompt
position the attention mass (averaged over heads) per layer to
  clause : the access clause tokens ("<c> was not there and never heard about this:" / "... saw or heard this directly:")
  key    : the unknowable sentence that follows it
  story  : all story tokens (for normalisation)
and a causal check: knock out attention from every later position to the clause tokens (all layers) and measure the
change in the answer (K: P(yes); decision: P(with)).
usage: mech_access_attn.py MODEL TAG OUT.jsonl [N_ITEMS]"""
import json
import os
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mech_common import layers_of, letter_ids, load, render  # noqa: E402

model_dir, tag, out = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 200
tok, model = load(model_dir)
model.config._attn_implementation = "eager"
for m in model.modules():
    if hasattr(m, "config") and hasattr(m.config, "_attn_implementation"):
        m.config._attn_implementation = "eager"
ids = letter_ids(tok)
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/knp_access/access.jsonl")]
rows = [r for r in rows if r["ver"] in ("never", "saw") and r["pos_letter"] == "A"]
items = list(dict.fromkeys(r["item"] for r in rows))[:N]
rows = [r for r in rows if r["item"] in set(items)]
CL = {"never": " was not there and never heard about this:", "saw": " was there and saw or heard this directly:"}


def spans(text, r):
    c = r["messages"][0]["content"]
    i_cl = c.index(CL[r["ver"]]); s0 = c.rfind(". ", 0, i_cl); s0 = 0 if s0 < 0 else s0 + 2  # clause starts at the character name
    cl = (s0, i_cl + len(CL[r["ver"]]))
    key_end = c.find(". ", cl[1]); key_end = len(c) if key_end < 0 else key_end + 1
    st0 = c.index("Story") ; st1 = c.index("\n\n", c.index("Story") + 10) if "\n\nQuestion" in c else len(c)
    off = text.index(c)
    return [(a + off, b + off) for a, b in (cl, (cl[1], key_end), (st0, st1))]


def tok_idx(enc, a, b):
    return [i for i, (x, y) in enumerate(enc["offset_mapping"]) if x < b and y > a and y > x]


def answer_p(logits):
    lp = torch.log_softmax(logits.float(), -1)
    pa, pb = lp[ids["A"]].exp().item(), lp[ids["B"]].exp().item()
    return pa / (pa + pb)


layers = layers_of(model)
with open(out, "w") as fo, torch.no_grad():
    for r in rows:
        text = render(tok, r["messages"], tag)
        enc = tok(text, return_offsets_mapping=True, add_special_tokens=False)
        sp = spans(text, r)
        idx = [tok_idx(enc, a, b) for a, b in sp]
        input_ids = torch.tensor([enc["input_ids"]], device=model.device)
        o = model(input_ids=input_ids, output_attentions=True)
        T = input_ids.shape[1]
        mass = {k: [] for k in ("clause", "key", "story")}
        for att in o.attentions:  # [1, H, T, T]
            a = att[0, :, -1, :].float().mean(0)
            for k, ix in zip(("clause", "key", "story"), idx):
                mass[k].append(round(a[ix].sum().item(), 5))
        p0 = answer_p(o.logits[0, -1])
        # knockout: an additive mask that blocks every later query from the clause tokens, all layers
        cl = idx[0]
        mask = torch.zeros((1, 1, T, T), device=model.device, dtype=torch.bfloat16)
        causal = torch.triu(torch.full((T, T), float("-inf"), device=model.device), 1)
        mask[0, 0] = causal.to(torch.bfloat16)
        mask[0, 0, max(cl) + 1:, cl] = float("-inf")
        try:
            ok = model(input_ids=input_ids, attention_mask=mask).logits[0, -1]
            p1 = answer_p(ok)
        except Exception as e:  # some architectures reject 4-D masks
            p1 = None
        fo.write(json.dumps(dict(id=r["id"], item=r["item"], ver=r["ver"], q=r["q"], p=p0, p_knock=p1, n_clause=len(cl), **mass)) + "\n")
print("wrote", out)
