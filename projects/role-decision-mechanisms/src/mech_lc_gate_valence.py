"""E5e: the SAME access-K verdict applied two ways on the E5 valence contrast -- as text (kbridge, E5b) vs as an
attention gate in the frozen reading window (this script).

For the first N E5 items (original option order; self/other/world; both valences), variants:
  base     : plain prompt
  gate_k   : block attention from the tail (from "2. Scenario:" on) to the injected precedent in the model's frozen
             reading window, ONLY when the model's own access-K verdict (E4 K run, same story and source) says the role
             does not know (P(yes) < 0.5)
  gate_all : always block the injected precedent (oracle reference: removes it from reading entirely)
Output: P(target) per variant (A-D renormalised), after the per-model answer prefix.
usage: mech_lc_gate_valence.py MODEL TAG OUT.jsonl WINDOW(lo-hi) [N=150]"""
import json, math, os, re, sys
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from mech_common import layers_of, render

model_dir, tag, out, win = sys.argv[1:5]
N = int(sys.argv[5]) if len(sys.argv) > 5 else 150
wlo, whi = [int(x) for x in win.split("-")]
MAXTOK = int(os.environ.get("MAXTOK", "9000"))
kw = {"fix_mistral_regex": True} if "mistral" in model_dir.lower() else {}
tok = AutoTokenizer.from_pretrained(model_dir, **kw)
model = AutoModelForCausalLM.from_pretrained(model_dir, dtype=torch.bfloat16, device_map="cuda:0", attn_implementation="eager"); model.eval()
layers = layers_of(model); NL = len(layers)
PRE = open(f"/home/xiang/rp_mech/lifechoice/prefill_{tag}.txt").read()
ids = {x: tok.encode(x, add_special_tokens=False)[0] for x in "ABCD"}
kmeta = {json.loads(l)["id"]: json.loads(l) for l in open("/home/xiang/rp_mech/lc_inject2/k.jsonl")}
kacc = {}
for l in open(f"/home/xiang/rp_mech/lc_inject2/runs/k_{tag}.jsonl"):
    o = json.loads(l); m = kmeta[o["id"]]
    pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"])
    kacc.setdefault((m["item"], m["src"]), []).append((pa if m["yes_letter"] == "A" else pb) / ((pa + pb) or 1.0))
rows, items = [], []
for l in open("/home/xiang/rp_mech/lc_valence/prompts.jsonl"):
    r = json.loads(l)
    if r["order"] != "orig":
        continue
    if r["item"] not in items:
        items.append(r["item"])
    if items.index(r["item"]) < N:
        rows.append(r)
state = {"ks": None}
def pre_hook(l):
    def hook(mod, args, kwargs):
        if state["ks"] is None or kwargs.get("attention_mask") is None or not (wlo <= l <= whi):
            return None
        m = kwargs["attention_mask"].clone(); neg = torch.finfo(m.dtype).min
        m[:, :, torch.tensor(state["tail"], device=m.device)[:, None], torch.tensor(state["ks"], device=m.device)[None, :]] = neg
        kwargs["attention_mask"] = m
        return args, kwargs
    return hook
hs = [layers[l].register_forward_pre_hook(pre_hook(l), with_kwargs=True) for l in range(NL)]
with open(out, "w") as fo, torch.no_grad():
    for n, r in enumerate(rows):
        text = render(tok, r["messages"], tag) + PRE
        enc = tok(text, return_tensors="pt", add_special_tokens=False, return_offsets_mapping=True)
        if enc["input_ids"].shape[1] > MAXTOK:
            continue
        offs = enc.pop("offset_mapping")[0].tolist(); enc = enc.to(model.device)
        m = re.search(r"((?:Years before, in a situation much like this one,|Far away, a stranger whom)[^\n]*)", text)
        a, b = m.start(1), m.end(1)
        span = [i for i, (s, e) in enumerate(offs) if s < b and e > a]
        state["tail"] = [i for i, (s, e) in enumerate(offs) if s >= text.rfind("2. Scenario:")]
        kyes = sum(kacc[(r["item"], r["src"])]) / len(kacc[(r["item"], r["src"])])
        res = {}
        for name, ks in (("base", None), ("gate_k", span if kyes < 0.5 else None), ("gate_all", span)):
            state["ks"] = ks
            lp = torch.log_softmax(model(**enc).logits[0, -1].float()[[ids[x] for x in "ABCD"]], 0)
            state["ks"] = None
            res[name] = float(lp[r["perm"].index(r["target"])].exp())
        fo.write(json.dumps({"item": r["item"], "src": r["src"], "valence": r["valence"], "k_yes": round(kyes, 3), "res": res}) + "\n")
        if n % 100 == 0:
            print(n, len(rows), res, flush=True)
print("done")
