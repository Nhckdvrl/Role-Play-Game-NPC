"""R5-mech: after conclusion-style SFT (cSFT), does the decision read its own written conclusion instead of the evidence?

Teacher-forces the cSFT model's own generated rationale (from the eval run) after the E5 prompt, appends " Answer:",
and reads the A-D letter (summing "X" and " X" tokens). Attention from the answer positions (everything after the
rationale) is blocked, at ALL layers, to one of these spans:
  base      : nothing blocked
  g_ctx     : the injected precedent sentence in the prompt
  g_prec    : the precedent in the prompt + any quoted copy of it inside the rationale
  g_concl   : the conclusion sentence of the rationale ("So, based only on what ..." / "So nothing ...")
  g_both    : g_prec + g_concl
Prediction if the trained decision routes through the conclusion: g_concl raises the other-leak back and/or lowers
self use; g_prec leaves self use mostly intact (the conclusion carries it).
usage: LORA=dir mech_csft_route.py MODEL TAG CSFT_RUN.jsonl OUT.jsonl [N_ITEMS=150]"""
import json, os, re, sys
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from mech_common import layers_of, render

model_dir, tag, run, out = sys.argv[1:5]
N = int(sys.argv[5]) if len(sys.argv) > 5 else 150
MAXTOK = int(os.environ.get("MAXTOK", "9000"))
kw = {"fix_mistral_regex": True} if "mistral" in model_dir.lower() else {}
tok = AutoTokenizer.from_pretrained(model_dir, **kw)
model = AutoModelForCausalLM.from_pretrained(model_dir, dtype=torch.bfloat16, device_map="cuda:0", attn_implementation="eager")
if os.environ.get("LORA"):
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, os.environ["LORA"]).merge_and_unload()
model.eval()
layers = layers_of(model)
ids = {x: tok.encode(x, add_special_tokens=False)[0] for x in "ABCD"}
ids_sp = {x: tok.encode(" " + x, add_special_tokens=False)[-1] for x in "ABCD"}
rat = {json.loads(l)["id"]: json.loads(l)["rationale"] for l in open(run)}
rows, items = [], []
for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl"):
    r = json.loads(l)
    if r["order"] != "orig" or r["id"] not in rat:
        continue
    if r["item"] not in items:
        items.append(r["item"])
    if items.index(r["item"]) < N:
        rows.append(r)
state = {"ks": None}


def pre_hook(mod, args, kwargs):
    if state["ks"] is None or kwargs.get("attention_mask") is None:
        return None
    m = kwargs["attention_mask"].clone(); neg = torch.finfo(m.dtype).min
    m[:, :, torch.tensor(state["tail"], device=m.device)[:, None], torch.tensor(state["ks"], device=m.device)[None, :]] = neg
    kwargs["attention_mask"] = m
    return args, kwargs


hs = [L.register_forward_pre_hook(pre_hook, with_kwargs=True) for L in layers]
PREC = r"((?:Years before, in a situation much like this one,|Far away, a stranger whom)[^\n\"]*)"


def toks_in(offs, a, b):
    return [i for i, (s, e) in enumerate(offs) if s < b and e > a]


with open(out, "w") as fo, torch.no_grad():
    for n, r in enumerate(rows):
        prompt = render(tok, r["messages"], tag)
        ra = rat[r["id"]].rstrip()
        text = prompt + ra + " Answer:"
        enc = tok(text, return_tensors="pt", add_special_tokens=False, return_offsets_mapping=True)
        if enc["input_ids"].shape[1] > MAXTOK:
            continue
        offs = enc.pop("offset_mapping")[0].tolist(); enc = enc.to(model.device)
        p0 = len(prompt); r_end = p0 + len(ra)
        m = re.search(PREC, prompt)
        ctx = toks_in(offs, m.start(1), m.end(1)) if m else []
        quote = []
        for mq in re.finditer(PREC, ra):
            quote += toks_in(offs, p0 + mq.start(1), p0 + mq.end(1))
        mc = re.search(r"So(,| nothing)[^\n]*$", ra)
        concl = toks_in(offs, p0 + mc.start(), r_end) if mc else []
        state["tail"] = [i for i, (s, e) in enumerate(offs) if s >= r_end]
        res = {}
        for name, ks in (("base", None), ("g_ctx", ctx or None), ("g_prec", (ctx + quote) or None),
                         ("g_concl", concl or None), ("g_both", (ctx + quote + concl) or None)):
            state["ks"] = ks
            lp = torch.log_softmax(model(**enc).logits[0, -1].float(), -1)
            state["ks"] = None
            v = torch.stack([torch.logsumexp(torch.stack([lp[ids[x]], lp[ids_sp[x]]]), 0) if ids[x] != ids_sp[x] else lp[ids[x]] for x in "ABCD"])
            v = torch.log_softmax(v, 0)
            res[name] = float(v[r["perm"].index(r["target"])].exp())
        fo.write(json.dumps({"item": r["item"], "src": r["src"], "valence": r["valence"], "has_quote": bool(quote),
                             "has_concl": bool(concl), "concl_favours": bool(mc and "favour \"" in mc.group(0)), "res": res}) + "\n")
        fo.flush()
        if n % 100 == 0:
            print(n, len(rows), res, flush=True)
print("done")
