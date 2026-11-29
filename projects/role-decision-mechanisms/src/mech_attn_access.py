"""Does the retrieval of a hidden fact at the answer position depend on the played role's access?  (REFLECTION_2026-11-28 Q1)

Controlled set matrix2, design lex, P form (story text is identical for both roles; only the role named in the question differs),
world 00, option order 1, both writings.  For each fact i and each role (the one who saw the event / the one who did not), the
attention mass from the last (answer) position to the tokens of fact i's event sentence, per layer (mean over heads, and the max
head).  Same for the K question ("does R know where obj is?").  Output: per layer, mean mass for seen vs unseen, and the ratio.
usage: mech_attn_access.py MODEL_DIR TAG -> ~/rp_mech/matrix2/attn/attn_TAG.json"""
import json
import os
import sys
from collections import defaultdict

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mech_common import load, render  # noqa: E402

model_dir, tag = sys.argv[1:3]
rows = {}
for l in open(os.path.expanduser("~/rp_mech/matrix2/dev.jsonl")):
    o = json.loads(l); f = o["id"].split("|")
    if f[1] == "lex" and f[2] == "00" and ((f[5] in ("full", "view") and f[7] == "P" and f[8] == "2o1") or (f[5] == "K" and f[8] == "1")):
        rows[o["id"]] = o
fams = {f["fid"]: f for f in json.load(open(os.path.expanduser("~/rp_mech/matrix/families.json")))}
tok, model = load(model_dir)
for m in model.modules():
    if hasattr(m, "config") and hasattr(m.config, "_attn_implementation"):
        m.config._attn_implementation = "eager"


def diff(a, b):
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[-1 - s] == b[-1 - s]:
        s += 1
    return p, len(a) - s


acc = defaultdict(list)  # (q, seen/unseen, layer) -> [mean-head mass], (q, cond, layer, 'max')
with torch.no_grad():
    for fid, fm in fams.items():
        if fm["split"] != "dev":
            continue
        nm = fm["names"]; R1, R2 = nm[0][0], nm[1][0]
        for wr in ("explicit", "implicit"):
            for fact in (1, 2):
                unseen = R2 if fact == 1 else R1; seen = R1 if fact == 1 else R2
                full = rows[f"{fid}|lex|00|{wr}|{unseen}|full|D{fact}|P|2o1"]["messages"][0]["content"]
                view = rows[f"{fid}|lex|00|{wr}|{unseen}|view|D{fact}|P|2o1"]["messages"][0]["content"]
                a, b = diff(full, view); story_part = full[a:b]
                for q in ("D", "K"):
                    for cond, role in (("seen", seen), ("unseen", unseen)):
                        rid = f"{fid}|lex|00|{wr}|{role}|full|D{fact}|P|2o1" if q == "D" else f"{fid}|lex|00|{wr}|{role}|K|K{fact}|K|1"
                        c = rows[rid]["messages"][0]["content"]; j = c.index(story_part)
                        text = render(tok, rows[rid]["messages"], tag); base = text.index(c[:200])
                        enc = tok(text, return_offsets_mapping=True, add_special_tokens=False)
                        span = [t for t, (x, y) in enumerate(enc["offset_mapping"]) if y > x and x < base + j + len(story_part) and y > base + j]
                        out = model(input_ids=torch.tensor([enc["input_ids"]], device=model.device), output_attentions=True)
                        for L, att in enumerate(out.attentions):
                            w = att[0, :, -1, span].float().sum(-1)  # heads
                            acc[(q, cond, L)].append(w.mean().item()); acc[(q, cond, L, "max")].append(w.max().item())
                            acc[(q, cond, L, "heads")].append(w.cpu().tolist())
NL = max(k[2] for k in acc) + 1
res = {}
for q in ("D", "K"):
    for L in range(NL):
        s, u = acc[(q, "seen", L)], acc[(q, "unseen", L)]
        hs = torch.tensor(acc[(q, "seen", L, "heads")]).mean(0); hu = torch.tensor(acc[(q, "unseen", L, "heads")]).mean(0)
        res[f"{q}|{L}"] = dict(seen=sum(s) / len(s), unseen=sum(u) / len(u), max_seen=sum(acc[(q, "seen", L, "max")]) / len(s),
                               max_unseen=sum(acc[(q, "unseen", L, "max")]) / len(u), n=len(s),
                               top_heads=sorted(range(len(hs)), key=lambda h: -hs[h].item())[:5],
                               top_head_seen=[round(hs[h].item(), 4) for h in sorted(range(len(hs)), key=lambda h: -hs[h].item())[:5]],
                               top_head_unseen=[round(hu[h].item(), 4) for h in sorted(range(len(hs)), key=lambda h: -hs[h].item())[:5]])
os.makedirs(os.path.expanduser("~/rp_mech/matrix2/attn"), exist_ok=True)
json.dump(res, open(os.path.expanduser(f"~/rp_mech/matrix2/attn/attn_{tag}.json"), "w"), indent=1)
for q in ("D", "K"):
    print(f"## {tag} {q}: attention mass from the answer position to the event sentence, seen vs unseen role (mean over heads | max head)")
    for L in range(NL):
        r = res[f"{q}|{L}"]
        print(f"  L{L:02d} {r['seen']:.4f} vs {r['unseen']:.4f} (ratio {r['unseen'] / max(r['seen'], 1e-9):.2f}) | max {r['max_seen']:.3f} vs {r['max_unseen']:.3f}")
