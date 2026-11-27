"""CPSD-direct (METHOD_PROTOCOL.md section 4): counterfactual privileged self-distillation of the decision.
Student = base model + LoRA, reading the FULL story; teacher = the same base model (LoRA off, frozen) reading the
character's gold CLEAN VIEW.  Loss = KL(teacher || student) over the two answer letters at the answer position (both
renormalised to A/B).  Probes the character does know are trained too: their view keeps the information, so the teacher
still prefers the knowledge option there (guard against over-caution).  Minimal LoRA of my own (the cluster vllm env has
no peft).  The answer position follows the vLLM scorer exactly: chat template + "My choice: **" prefill.

stages
  train MODEL TAG OUTDIR LR EPOCHS     : MV train split, both option orders, P and EU modes -> OUTDIR/lora.pt, OUTDIR/train.log
  score MODEL TAG LORA PROMPTS OUT VER : P(A), P(B) for every row of PROMPTS (rows with ver == "full" only when VER is given;
                                          ids rewritten with ver = VER) -> OUT {id, lpA, lpB}
usage: method_cpsd.py train|score ..."""
import json
import math
import os
import random
import sys
import time

import torch
import torch.nn as nn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mech_common import layers_of, letter_ids, load, render  # noqa: E402

PREFILL = "My choice: **"
TARGETS = ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")


class LoRALinear(nn.Module):
    def __init__(self, base, r=16, alpha=32):
        super().__init__()
        self.base, self.scale, self.on = base, alpha / r, True
        self.A = nn.Parameter(torch.empty(r, base.in_features, dtype=torch.float32, device=base.weight.device))
        self.B = nn.Parameter(torch.zeros(base.out_features, r, dtype=torch.float32, device=base.weight.device))
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))

    def forward(self, x):
        y = self.base(x)
        if self.on:
            y = y + ((x.float() @ self.A.T) @ self.B.T * self.scale).to(y.dtype)
        return y


def add_lora(model):
    mods = []
    for layer in layers_of(model):
        for name, m in list(layer.named_modules()):
            leaf = name.split(".")[-1]
            if leaf in TARGETS and isinstance(m, nn.Linear):
                parent = layer.get_submodule(".".join(name.split(".")[:-1])) if "." in name else layer
                lm = LoRALinear(m); setattr(parent, leaf, lm); mods.append(lm)
    for p in model.parameters():
        p.requires_grad_(False)
    for lm in mods:
        lm.A.requires_grad_(True); lm.B.requires_grad_(True)
    return mods


def set_lora(mods, on):
    for m in mods:
        m.on = on


def ids_of(tok, tag, messages):
    return tok(render(tok, messages, tag) + PREFILL, add_special_tokens=False, return_tensors="pt")["input_ids"]


def ab_logits(model, x, ids):
    lg = model(input_ids=x.to(model.device)).logits[0, -1].float()
    return torch.stack([lg[ids["A"]], lg[ids["B"]]])


def train_rows():
    from build_mv import view  # noqa
    MV = os.path.expanduser("~/rp_mech/mv")
    sp = json.load(open(f"{MV}/mv_split.json"))["stories"]
    rows = []
    for l in open(f"{MV}/mv_clean.jsonl"):
        s = json.loads(l)
        if sp[s["id"]] != "train":
            continue
        full = " ".join(g["text"] for g in s["segments"])
        for q in s["probes"]:
            c = q["character"]; vw = view(s, c)
            for wf in (1, 0):
                a, b = (q["option_with_knowledge"], q["option_without_knowledge"]) if wf else (q["option_without_knowledge"], q["option_with_knowledge"])
                for mode in ("P", "EU"):
                    mk = lambda st: (f"Story: {st}\n\nQuestion: {q['question']}\nA. {a}\nB. {b}\nAnswer with the letter A or B only." if mode == "P" else
                                     f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q['question']}\n"
                                     f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
                    rows.append(dict(id=f"{s['id']}|{q['pid']}|{mode}|{wf}", correct=q["correct"],
                                     full=[{"role": "user", "content": mk(full)}], view=[{"role": "user", "content": mk(vw)}]))
    return rows


if __name__ == "__main__":
    stage = sys.argv[1]
    if stage == "train":
        model_dir, tag, outdir, lr, epochs = sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]), int(sys.argv[6])
        os.makedirs(outdir, exist_ok=True); log = open(f"{outdir}/train.log", "a")
        tok, model = load(model_dir); ids = letter_ids(tok)
        model.gradient_checkpointing_enable() if os.environ.get("GC") else None
        rows = train_rows(); random.Random(0).shuffle(rows)
        # teacher distributions on the clean view, once (base model, no LoRA yet)
        tpath = f"{outdir}/../teacher_{tag}.json"
        if os.path.exists(tpath):
            T = json.load(open(tpath))
        else:
            T = {}
            with torch.no_grad():
                for k, r in enumerate(rows):
                    T[r["id"]] = torch.log_softmax(ab_logits(model, ids_of(tok, tag, r["view"]), ids), -1).tolist()
                    if k % 500 == 0:
                        print("teacher", k, len(rows), file=log, flush=True)
            json.dump(T, open(tpath, "w"))
        mods = add_lora(model)
        params = [p for m in mods for p in (m.A, m.B)]
        opt = torch.optim.AdamW(params, lr=lr, weight_decay=0.0)
        BS = 8; steps = epochs * len(rows) // BS; step = 0; t0 = time.time()
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 30) * max(0.0, 1 - s / steps))
        model.train()
        for ep in range(epochs):
            order = list(range(len(rows))); random.Random(ep + 1).shuffle(order)
            run = 0.0
            for j in range(0, len(order) - BS + 1, BS):
                opt.zero_grad()
                for i in order[j:j + BS]:
                    r = rows[i]; lt = torch.tensor(T[r["id"]], device=model.device)
                    ls = torch.log_softmax(ab_logits(model, ids_of(tok, tag, r["full"]), ids), -1)
                    loss = torch.sum(lt.exp() * (lt - ls)) / BS
                    loss.backward(); run += loss.item()
                torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); step += 1
                if step % 50 == 0:
                    print(f"ep {ep} step {step}/{steps} kl {run / 50:.4f} {time.time() - t0:.0f}s", file=log, flush=True); run = 0.0
        torch.save({f"{k}": (m.A.detach().cpu(), m.B.detach().cpu()) for k, m in enumerate(mods)}, f"{outdir}/lora.pt")
        print("saved", file=log, flush=True)
    elif stage == "score":
        model_dir, tag, lora, prompts, out = sys.argv[2:7]
        ver = sys.argv[7] if len(sys.argv) > 7 else None
        tok, model = load(model_dir); ids = letter_ids(tok)
        if lora != "none":
            mods = add_lora(model); sd = torch.load(lora)
            for k, m in enumerate(mods):
                m.A.data, m.B.data = sd[str(k)][0].to(m.A.device), sd[str(k)][1].to(m.B.device)
        model.eval()
        with open(out, "w") as fo, torch.no_grad():
            for l in open(prompts):
                r = json.loads(l)
                if ver and r.get("ver") != "full":
                    continue
                lp = torch.log_softmax(model(input_ids=ids_of(tok, tag, r["messages"]).to(model.device)).logits[0, -1].float(), -1)
                rid = r["id"]
                if ver:
                    p = rid.split("|"); p[2] = ver; rid = "|".join(p)
                fo.write(json.dumps(dict(id=rid, lpA=lp[ids["A"]].item(), lpB=lp[ids["B"]].item())) + "\n")
        print("wrote", out)
