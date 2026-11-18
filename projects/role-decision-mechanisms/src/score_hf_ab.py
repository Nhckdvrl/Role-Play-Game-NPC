"""A/B next-token log-probs with plain transformers (no vLLM; small memory footprint, can share a GPU with training).
Output lines compatible with score_ab.py: {"id", "lpA", "lpB"}. usage: score_hf_ab.py MODEL TAG PROMPTS.jsonl OUT.jsonl"""
import json, sys
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from mech_common import letter_ids, render
model_dir, tag, inp, out = sys.argv[1:5]
kw = {"fix_mistral_regex": True} if "mistral" in model_dir.lower() else {}
tok = AutoTokenizer.from_pretrained(model_dir, **kw)
model = AutoModelForCausalLM.from_pretrained(model_dir, dtype=torch.bfloat16, device_map="cuda:0"); model.eval()
ids = letter_ids(tok)
with open(out, "w") as fo, torch.no_grad():
    for n, l in enumerate(open(inp)):
        r = json.loads(l)
        enc = tok(render(tok, r["messages"], tag), return_tensors="pt", add_special_tokens=False).to(model.device)
        lp = torch.log_softmax(model(**enc).logits[0, -1].float(), -1)
        fo.write(json.dumps({"id": r["id"], "model": tag, "lpA": float(lp[ids["A"]]), "lpB": float(lp[ids["B"]])}) + "\n")
print("wrote", out)
