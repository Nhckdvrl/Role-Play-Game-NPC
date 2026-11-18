"""E28: why does a qualifier AFTER the unknowable sentence S reach the decision while the same qualifier BEFORE S does
not (E27/E27c)?  On E27c prompts (pos.jsonl; decision P mode and K, option order A=with), versions acc_p1_b/a,
lab_p1_b/a, tru_p1_b/a, record at the final position the attention mass (mean over heads, per layer) to the clause and
to S, and two causal knockouts of the clause:
  knock_all  : every later position is blocked from the clause tokens (for "_b" this includes S itself)
  knock_late : only positions after S are blocked (for "_b": S may still read the clause; for "_a" same as knock_all)
Reading: if in "_b" the decision depends on the clause only through S (knock_late ~ 0, knock_all > 0), the qualifier
is folded into S's representation; if neither moves the decision, the qualifier never reaches it.
usage: mech_pos_knock.py MODEL TAG OUT.jsonl [N_ITEMS]"""
import json
import os
import sys

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load as load_items  # noqa: E402
from build_knp_pos import versions  # noqa: E402
from mech_common import letter_ids, load, render  # noqa: E402

model_dir, tag, out = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 150
VERS = ("acc_p1_b", "acc_p1_a", "lab_p1_b", "lab_p1_a", "tru_p1_b", "tru_p1_a")
tok, model = load(model_dir)
for m in model.modules():
    if hasattr(m, "config") and hasattr(m.config, "_attn_implementation"):
        m.config._attn_implementation = "eager"
ids = letter_ids(tok)
byid = {it["id"]: it for it in load_items("/home/xiang/rp_mech/data_ext/knp")}
rows = [json.loads(l) for l in open(os.path.expanduser("~/rp_mech/knp_pos/pos.jsonl"))]
rows = [r for r in rows if r["ver"] in VERS and r["pos_letter"] == "A" and r["q"] in ("DP", "K")]
items = list(dict.fromkeys(r["item"] for r in rows))[:N]
rows = [r for r in rows if r["item"] in set(items)]


def clause_spans(content, it, v):
    c, key = it["character"], it["implausible_knowledge"].strip()
    s = versions(c, key)[v]
    k0 = key[0].lower() + key[1:] if key[:2] != "I " else key
    kd = key.rstrip(".!?”\"")
    i = content.index(s)
    if v.endswith("_b"):
        j = s.rindex(k0) if k0 in s else s.rindex(key)
        return (i, i + j), (i + j, i + len(s))           # clause, S
    L = len(kd) if v.startswith("tru_p1") else len(key)
    return (i + L, i + len(s)), (i, i + L)


def tok_idx(enc, a, b):
    return [i for i, (x, y) in enumerate(enc["offset_mapping"]) if x < b and y > a and y > x]


def answer_p(logits):
    lp = torch.log_softmax(logits.float(), -1)
    pa, pb = lp[ids["A"]].exp().item(), lp[ids["B"]].exp().item()
    return pa / (pa + pb)


def knock(input_ids, cl, start):
    T = input_ids.shape[1]
    mask = torch.triu(torch.full((T, T), float("-inf"), device=model.device), 1).to(torch.bfloat16)[None, None].clone()
    mask[0, 0, start:, cl] = float("-inf")
    return answer_p(model(input_ids=input_ids, attention_mask=mask).logits[0, -1])


with open(out, "w") as fo, torch.no_grad():
    for r in rows:
        it = byid[r["item"]]; content = r["messages"][-1]["content"]
        text = render(tok, r["messages"], tag)
        off = text.index(content)
        (c0, c1), (s0, s1) = clause_spans(content, it, r["ver"])
        enc = tok(text, return_offsets_mapping=True, add_special_tokens=False)
        cl = tok_idx(enc, c0 + off, c1 + off); S = tok_idx(enc, s0 + off, s1 + off)
        input_ids = torch.tensor([enc["input_ids"]], device=model.device)
        o = model(input_ids=input_ids, output_attentions=True)
        mc, ms = [], []
        for att in o.attentions:
            a = att[0, :, -1, :].float().mean(0)
            mc.append(round(a[cl].sum().item(), 5)); ms.append(round(a[S].sum().item(), 5))
        p0 = answer_p(o.logits[0, -1]); del o
        pa = knock(input_ids, cl, max(cl) + 1)
        pl = knock(input_ids, cl, max(max(S), max(cl)) + 1)
        fo.write(json.dumps(dict(id=r["id"], item=r["item"], ver=r["ver"], q=r["q"], p=p0, knock_all=pa, knock_late=pl,
                                 n_clause=len(cl), n_S=len(S), att_clause=mc, att_S=ms)) + "\n")
print("wrote", out)
