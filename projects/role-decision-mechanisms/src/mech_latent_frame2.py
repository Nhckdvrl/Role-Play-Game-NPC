"""F3b: same as mech_latent_frame.py, plus CONCLUSION questions ("Based only on what <role> knows, would <role> see
<pos option> as a good idea?") on the same dev contexts, to test whether a mental-state question about one option
yields a role-filtered internal state while the action question does not.

Is the role-frame (belief) answer computed latently inside DECISION prompts, or not computed at all?

collect: final-position residuals (every 2nd layer, unit-normalised) for dev belief-K, reality-K (12 trust families,
         build_reality_k.py) and decision prompts (s2 EU/P wording 0, same families), with labels.
analyze (CPU): an attitude direction is fit on BELIEF-K states of self items (pos vs neg), on one half of the families;
         it is read out on the other half for every prompt type and owner. The readout's source pattern
         (world/self, other/self) in the DECISION states tells whether the latent attitude is belief-framed
         (computed but unused) or reality-framed (not computed).
usage: mech_latent_frame.py collect MODEL TAG OUT_PREFIX
       mech_latent_frame.py analyze OUT_PREFIX
"""
import json
import sys

import numpy as np

sub = sys.argv[1]
if sub == "analyze":
    pref = sys.argv[2]
    X = np.load(f"{pref}_X.npy").astype(np.float32); meta = [json.loads(l) for l in open(f"{pref}_meta.jsonl")]
    layers = json.load(open(f"{pref}_layers.json"))
    fams = sorted({m["family"] for m in meta}); half = {f: i % 2 for i, f in enumerate(fams)}
    typ = np.array([m["type"] for m in meta]); own = np.array([m["owner"] for m in meta]); form = np.array([m["form"] for m in meta])
    val = np.array([m["valence"] for m in meta]); hf = np.array([half[m["family"]] for m in meta])
    print(f"{'layer':>5s} " + " ".join(f"{t + ':' + s:>16s}" for t in ("belief", "reality", "decision", "concl") for s in ("self", "oth/self", "wld/self")))
    TYPES = [t for t in ("belief", "reality", "decision", "concl") if (typ == t).any()]
    print("types:", TYPES)
    for li, L in enumerate(layers):
        res = {}
        for tr in (0, 1):
            m_tr = (typ == "belief") & (own == "self") & (form == "exp") & (hf == tr)
            w = X[m_tr & (val == "pos"), li].mean(0) - X[m_tr & (val == "neg"), li].mean(0)
            for t in TYPES:
                for o, f in (("self", "exp"), ("other", "exp"), ("world", "exp")):
                    m = (typ == t) & (own == o) & (form == f) & (hf != tr)
                    s = (X[m & (val == "pos"), li] @ w).mean() - (X[m & (val == "neg"), li] @ w).mean()
                    res.setdefault((t, o), []).append(s)
        cells = []
        for t in TYPES:
            se = np.mean(res[(t, "self")])
            cells += [f"{se:16.3f}", f"{np.mean(res[(t, 'other')]) / se:16.2f}", f"{np.mean(res[(t, 'world')]) / se:16.2f}"]
        print(f"{L:5d} " + " ".join(cells))
    sys.exit(0)

import torch  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402
from mech_common import render  # noqa: E402

model_dir, tag, outp = sys.argv[2:5]
kw = {"fix_mistral_regex": True} if "mistral" in model_dir.lower() else {}
tok = AutoTokenizer.from_pretrained(model_dir, **kw)
model = AutoModelForCausalLM.from_pretrained(model_dir, dtype=torch.bfloat16, device_map="cuda:0"); model.eval()
rows = []
for r in map(json.loads, open("/home/xiang/rp_mech/reality/prompts.jsonl")):
    if r["owner"] in ("self", "other", "world"):
        rows.append((r, r["frame"]))
fams = {r["family"] for r, _ in rows}
from families import FAMILIES as _F
_OPT = {f["id"]: f for f in _F}
for r in map(json.loads, open("/home/xiang/rp_mech/s2/data/prompts.jsonl")):
    if r["mode"] in ("EU", "P") and r["para"] == 0 and r["family"] in fams and r["owner"] in ("self", "other", "world") and r.get("iv", "plain") == "plain":
        rows.append((r, "decision"))
        if r["mode"] == "EU" and r["pos_letter"] == "A" and r["conv"] == "pos_costly":
            import re as _re
            c = r["messages"][-1]["content"]; role = _re.search(r"You are (\w+)\.", c).group(1)
            ctx = c[c.find("Characters in this story"):c.rfind("\n\nWhat do you do?")].strip()  # card + situation
            opt = _OPT[r["family"]]["opt_pos"].rstrip(".")
            for yf in (True, False):
                a, b = ("Yes", "No") if yf else ("No", "Yes")
                q = f"{ctx}\n\nQuestion: Based only on what {role} knows, would {role} see this as a good idea: \"{opt}\"?\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
                rr = dict(r); rr["mode"] = "C"; rr["messages"] = [{"role": "user", "content": q}]
                rows.append((rr, "concl"))
NL = model.config.num_hidden_layers if hasattr(model.config, "num_hidden_layers") else model.config.text_config.num_hidden_layers
LAY = list(range(2, NL + 1, 2))
X, meta = [], []
with torch.no_grad():
    for n, (r, t) in enumerate(rows):
        enc = tok(render(tok, r["messages"], tag), return_tensors="pt", add_special_tokens=False).to(model.device)
        hs = model(**enc, output_hidden_states=True).hidden_states
        v = torch.stack([hs[L][0, -1].float() for L in LAY]); v = v / v.norm(dim=-1, keepdim=True)
        X.append(v.cpu().numpy().astype(np.float16))
        meta.append({"type": t, "family": r["family"], "owner": r["owner"], "form": r["form"], "valence": r["valence"], "mode": r["mode"]})
        if n % 200 == 0:
            print(n, len(rows), flush=True)
np.save(f"{outp}_X.npy", np.stack(X)); json.dump(LAY, open(f"{outp}_layers.json", "w"))
with open(f"{outp}_meta.jsonl", "w") as f:
    for m in meta:
        f.write(json.dumps(m) + "\n")
print("done")
