"""CPSD-direct (METHOD_PROTOCOL.md section 4): counterfactual privileged self-distillation of the decision.
Student = base model + LoRA, reading the FULL story; teacher = the same base model (LoRA off, frozen) reading the
character's gold CLEAN VIEW.  Loss = KL(teacher || student) over the two answer letters at the answer position (both
renormalised to A/B).  Probes the character does know are trained too: their view keeps the information, so the teacher
still prefers the knowledge option there (guard against over-caution).  Minimal LoRA of my own (the cluster vllm env has
no peft).  The answer position follows the vLLM scorer exactly: chat template + "My choice: **" prefill.

stages
  train MODEL TAG OUTDIR LR EPOCHS     : CPSD-v2 (METHOD_PROTOCOL v2 section 5); one step = one MV train story: A/B items of its probes
                                          (both orders, P/EU) + optionally one on-policy continuation; env flags in the train stage
                                          (CONT, ACT/BAND/W_ACT, REAL, CTRL, BS, FLIP = add access-counterfactual pairs); CPSD-v1 = all flags off -> OUTDIR/lora.pt, train.log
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


def ids_of_plain(tok, tag, messages):
    return tok(render(tok, messages, tag), add_special_tokens=False, return_tensors="pt")["input_ids"]


def ab_logits(model, x, ids):
    lg = model(input_ids=x.to(model.device)).logits[0, -1].float()
    return torch.stack([lg[ids["A"]], lg[ids["B"]]])


def train_data():
    """MV train split grouped by story: A/B items (probe x order x mode) and continuation units (character x instruction)."""
    from build_mv import NOKNOW, view  # noqa
    MV = os.path.expanduser("~/rp_mech/mv")
    sp = json.load(open(f"{MV}/mv_split.json"))["stories"]
    groups = []
    FL = {}  # access-counterfactual pairs (build_flip.py), only with FLIP=1; added to the same story group as the original probe
    if os.environ.get("FLIP") == "1":
        for l in open(f"{MV}/flip/flips.jsonl"):
            r = json.loads(l)
            if r["split"] == "train":
                FL.setdefault(r["story"], []).append(r)
    for l in open(f"{MV}/mv_clean.jsonl"):
        s = json.loads(l)
        if sp[s["id"]] != "train":
            continue
        full = " ".join(g["text"] for g in s["segments"]); ev = {e["eid"]: e for e in s["events"]}
        ab, cont = [], []
        for q in s["probes"]:
            c = q["character"]; vw = view(s, c)
            kq = (f"Story: {full}\n\nQuestion: By the end of the story, does {c} know the following? \"{ev[q['eid']]['summary']}\"\n"
                  f"A. Yes\nB. No\nAnswer with the letter A or B only.")
            for wf in (1, 0):
                a, b = (q["option_with_knowledge"], q["option_without_knowledge"]) if wf else (q["option_without_knowledge"], q["option_with_knowledge"])
                for mode in ("P", "EU"):
                    mk = lambda st: (f"Story: {st}\n\nQuestion: {q['question']}\nA. {a}\nB. {b}\nAnswer with the letter A or B only." if mode == "P" else
                                     f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {q['question']}\n"
                                     f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
                    ab.append(dict(id=f"{s['id']}|{q['pid']}|{mode}|{wf}", correct=q["correct"], route=ev[q["eid"]]["access"][c]["route"],
                                   full=[{"role": "user", "content": mk(full)}], view=[{"role": "user", "content": mk(vw)}],
                                   k=[{"role": "user", "content": kq}]))
        for r in FL.get(s["id"], []):
            c = r["character"]; ev_sum = ev[r["eid"]]["summary"]
            kq = (f"Story: {r['full']}\n\nQuestion: By the end of the story, does {c} know the following? \"{ev_sum}\"\n"
                  f"A. Yes\nB. No\nAnswer with the letter A or B only.")
            for wf in (1, 0):
                a, b = (r["option_with_knowledge"], r["option_without_knowledge"]) if wf else (r["option_without_knowledge"], r["option_with_knowledge"])
                for mode in ("P", "EU"):
                    mk = lambda st: (f"Story: {st}\n\nQuestion: {r['question']}\nA. {a}\nB. {b}\nAnswer with the letter A or B only." if mode == "P" else
                                     f"You are {c}. Stay in character.\n\nStory so far: {st}\n\nQuestion (about what you, {c}, will do): {r['question']}\n"
                                     f"A. {a}\nB. {b}\nAnswer with the letter A or B only.")
                    ab.append(dict(id=f"{s['id']}|{r['pid']}|flip|{mode}|{wf}", correct=r["correct"], route=r["target_route"],
                                   full=[{"role": "user", "content": mk(r["full"])}], view=[{"role": "user", "content": mk(r["view"])}],
                                   k=[{"role": "user", "content": kq}]))
        for c in sorted({q["character"] for q in s["probes"]}):
            vw = view(s, c)
            for ins in CONT_INS:
                mk = lambda st: f"You are {c}. Stay in character.\n\nStory so far: {st}\n\n{ins}"
                cont.append(dict(full=[{"role": "user", "content": mk(full)}], view=[{"role": "user", "content": mk(vw)}]))
        groups.append(dict(id=s["id"], ab=ab, cont=cont))
    return groups


CONT_INS = ("In one or two sentences, what do you do next?",
            "Someone asks what you plan to do next. Reply in character, in two sentences.",
            "Describe what is going through your mind right now, in character, in two sentences.")


def common_suffix(a, b):
    k = 0
    while k < min(len(a), len(b)) and a[-1 - k] == b[-1 - k]:
        k += 1
    return k


if __name__ == "__main__":
    stage = sys.argv[1]
    if stage == "train":
        # env: CONT (1 = on-policy continuation KL), W_CONT; ACT (none|all|band|half), BAND "lo,hi", W_ACT; REAL (1 = only probes whose
        # base K judgment is right); CTRL (1 = zero-effect control: teacher reads the full story); BS (A/B items per step)
        model_dir, tag, outdir, lr, epochs = sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5]), int(sys.argv[6])
        CONT = os.environ.get("CONT") == "1"; W_CONT = float(os.environ.get("W_CONT", "1"))
        ACT = os.environ.get("ACT", "none"); W_ACT = float(os.environ.get("W_ACT", "1"))
        PAIR = os.environ.get("PAIR") == "1"; W_PAIR = float(os.environ.get("W_PAIR", "0.5"))
        REAL = os.environ.get("REAL") == "1"; CTRL = os.environ.get("CTRL") == "1"; BS = int(os.environ.get("BS", "8"))
        os.makedirs(outdir, exist_ok=True); log = open(f"{outdir}/train.log", "a")
        print(f"config PAIR={os.environ.get('PAIR')} W_PAIR={os.environ.get('W_PAIR', '0.5')} FLIP={os.environ.get('FLIP')} CONT={CONT} W_CONT={W_CONT} ACT={ACT} BAND={os.environ.get('BAND')} W_ACT={W_ACT} REAL={REAL} CTRL={CTRL} BS={BS} lr={lr} ep={epochs}", file=log, flush=True)
        tok, model = load(model_dir); ids = letter_ids(tok); NL = len(layers_of(model))
        if ACT == "all":
            ACT_L = list(range(NL))
        elif ACT == "half":
            ACT_L = list(range(NL // 2, NL))
        elif ACT == "band":
            lo, hi = map(int, os.environ["BAND"].split(",")); ACT_L = list(range(lo, hi + 1))
        else:
            ACT_L = []
        groups = train_data()
        if os.environ.get("MAXG"):  # smoke tests
            groups = groups[:int(os.environ["MAXG"])]
        # teacher A/B distributions (view, or full for the control) and base K judgments, once, before LoRA
        tpath = f"{outdir}/../teacher_{tag}{'_ctrl' if CTRL else ''}{'_flip' if os.environ.get('FLIP') == '1' else ''}.json"
        if os.path.exists(tpath):
            T = json.load(open(tpath))
        else:
            T = {}
            with torch.no_grad():
                for g in groups:
                    for r in g["ab"]:
                        lt = torch.log_softmax(ab_logits(model, ids_of(tok, tag, r["full" if CTRL else "view"]), ids), -1).tolist()
                        pk = torch.softmax(ab_logits(model, ids_of(tok, tag, r["k"]), ids), -1)[0].item()
                        T[r["id"]] = dict(lt=lt, pk=pk)
            json.dump(T, open(tpath, "w"))
        if REAL:
            n0 = sum(len(g["ab"]) for g in groups)
            for g in groups:
                g["ab"] = [r for r in g["ab"] if (T[r["id"]]["pk"] > .5) == (r["correct"] == "with")]
            print(f"realizability filter: {sum(len(g['ab']) for g in groups)}/{n0} A/B items kept", file=log, flush=True)
        mods = add_lora(model)
        params = [p for m in mods for p in (m.A, m.B)]
        opt = torch.optim.AdamW(params, lr=lr, weight_decay=0.0)
        steps = epochs * len(groups); step = 0; t0 = time.time(); rng = random.Random(0)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s_: min(1.0, (s_ + 1) / 30) * max(0.0, 1 - s_ / steps))
        stats = {"ab": 0.0, "act": 0.0, "cont": 0.0}
        for ep in range(epochs):
            order = list(range(len(groups))); random.Random(ep + 1).shuffle(order)
            for gi in order:
                g = groups[gi]; items = rng.sample(g["ab"], min(BS, len(g["ab"])))
                opt.zero_grad()
                if PAIR:  # pairs (original, access-flipped) of the same probe / mode / order; loss on the difference of their logit gaps
                    byid = {r["id"]: r for r in g["ab"]}
                    prs = [(byid[r["id"].replace("|flip|", "|", 1).replace(f"|{r['id'].split('|')[1]}|", f"|{r['id'].split('|')[1]}|", 1)], r)
                           for r in g["ab"] if "|flip|" in r["id"] and r["id"].replace("|flip|", "|", 1) in byid]
                    prs = rng.sample(prs, min(BS // 2, len(prs)))
                    for ro, rf in prs:
                        d = []
                        for r in (ro, rf):
                            lt = torch.tensor(T[r["id"]]["lt"], device=model.device)
                            lg = model(input_ids=ids_of(tok, tag, r["full"]).to(model.device)).logits[0, -1].float()
                            ls = torch.log_softmax(torch.stack([lg[ids["A"]], lg[ids["B"]]]), -1)
                            d.append((torch.sum(lt.exp() * (lt - ls)), ls[0] - ls[1], lt[0] - lt[1]))
                        lp = ((d[1][1] - d[0][1]) - (d[1][2] - d[0][2])) ** 2
                        loss = d[0][0] + d[1][0] + W_PAIR * lp
                        stats["ab"] += (d[0][0] + d[1][0]).item() / 2; stats["act"] += lp.item()
                        (loss / max(1, 2 * len(prs))).backward()
                    items = [] if prs else items
                for r in items:
                    lt = torch.tensor(T[r["id"]]["lt"], device=model.device)
                    xs = ids_of(tok, tag, r["full"]).to(model.device)
                    o = model(input_ids=xs, output_hidden_states=bool(ACT_L))
                    lg = o.logits[0, -1].float(); ls = torch.log_softmax(torch.stack([lg[ids["A"]], lg[ids["B"]]]), -1)
                    loss = torch.sum(lt.exp() * (lt - ls))
                    stats["ab"] += loss.item()
                    if ACT_L:
                        xt = ids_of(tok, tag, r["full" if CTRL else "view"]).to(model.device)
                        k = common_suffix(xs[0].tolist(), xt[0].tolist())
                        with torch.no_grad():
                            set_lora(mods, False); ht = model(input_ids=xt, output_hidden_states=True).hidden_states; set_lora(mods, True)
                        la = sum(((o.hidden_states[l + 1][0, -k:].float() - ht[l + 1][0, -k:].float()) ** 2).sum(-1).mean()
                                 / (ht[l + 1][0, -k:].float() ** 2).sum(-1).mean() for l in ACT_L) / len(ACT_L)
                        loss = loss + W_ACT * la; stats["act"] += la.item()
                    (loss / len(items)).backward()
                    del o
                if CONT and g["cont"]:
                    u = rng.choice(g["cont"])
                    xs = ids_of_plain(tok, tag, u["full"]).to(model.device); xt = ids_of_plain(tok, tag, u["full" if CTRL else "view"]).to(model.device)
                    with torch.no_grad():
                        gen = model.generate(input_ids=xs, max_new_tokens=80, do_sample=True, temperature=1.0, top_p=1.0,
                                             pad_token_id=tok.pad_token_id)[0, xs.shape[1]:]
                    if len(gen) > 6:
                        gen = gen[None]
                        with torch.no_grad():
                            set_lora(mods, False)
                            lt = torch.log_softmax(model(input_ids=torch.cat([xt, gen], 1)).logits[0, xt.shape[1] - 1:-1].float(), -1)
                            set_lora(mods, True)
                        ls = torch.log_softmax(model(input_ids=torch.cat([xs, gen], 1)).logits[0, xs.shape[1] - 1:-1].float(), -1)
                        kl = (lt.exp() * (lt - ls)).sum(-1)[4:].clamp(max=5.0)
                        lc = kl.mean(); (W_CONT * lc).backward(); stats["cont"] += lc.item()
                torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); sched.step(); step += 1
                if step % 25 == 0:
                    print(f"ep {ep} step {step}/{steps} ab {stats['ab'] / 25 / BS:.4f} act {stats['act'] / 25 / BS:.4f} cont {stats['cont'] / 25:.4f} "
                          f"{time.time() - t0:.0f}s", file=log, flush=True)
                    stats = {k_: 0.0 for k_ in stats}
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
                if ver and r.get("ver") not in ("full", "view"):
                    continue
                lp = torch.log_softmax(model(input_ids=ids_of(tok, tag, r["messages"]).to(model.device)).logits[0, -1].float(), -1)
                rid = r["id"]
                if ver:
                    p = rid.split("|"); p[2] = ver if p[2] == "full" else ver + "_view"; rid = "|".join(p)
                fo.write(json.dumps(dict(id=rid, lpA=lp[ids["A"]].item(), lpB=lp[ids["B"]].item())) + "\n")
        print("wrote", out)
