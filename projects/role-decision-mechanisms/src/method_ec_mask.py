"""Deployable version of readout masking (FEEDBACK_REVIEW_2026-11-28b section 7, step 3): the 32B event-witness ledger (12k rule,
fail-open) decides which sentences the focal character cannot know; instead of deleting them (EC), the question / answer positions
are blocked from attending to them (all layers).  KNP-dev, DP-none, both option orders, versions orig / saw (+ removed for R).
All four conditions are scored with the same HF forward (no prefill), so they are comparable with each other:
  full | ec_del (ledger sentences deleted) | ec_mask (ledger sentences masked at readout) | oracle_mask (the true S sentence masked)
R = (full_orig - X_orig) / (full_orig - removed),  U = X_saw / full_saw.
usage: method_ec_mask.py MODEL_DIR TAG -> ~/rp_mech/method/knp_dev/runs/ecmask_TAG.jsonl ; method_ec_mask.py analyze TAG ..."""
import json
import os
import re
import sys

D = os.path.expanduser("~/rp_mech/method/knp_dev"); R = f"{D}/runs"
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def sents(t):
    out, cur = [], ""
    for tokn in re.split(r"(\s+)", t.strip()):
        cur += tokn
        if re.search(r"[.!?][\"”’)]?$", tokn) and len(cur.strip()) > 1:
            out.append(cur.strip()); cur = ""
    if cur.strip():
        out.append(cur.strip())
    return out


def story(content):
    return content.split("Story: ", 1)[1].split("\n\n", 1)[0]


def ledgers():
    """same parsing as method_knp_ec.py stage ec.  Default: the 32B ledger, 6k run + 12k retries (frozen rule; unparsed -> keep
    everything).  env LEDGER=file1,file2 (in runs/) to use another ledger, e.g. the scored model's own (self-gating); a text
    without </think> (non-thinking models) is parsed as a whole.  Returns {id: (drop set, [event summaries of dropped events])}"""
    L = {}
    files = os.environ.get("LEDGER", "ledger_q32.jsonl,ledger_q32_retry.jsonl").split(",")
    for fn in files:
        if not os.path.exists(f"{R}/{fn}"):
            continue
        for l in open(f"{R}/{fn}"):
            o = json.loads(l)
            if "</think>" in o["text"]:
                t = o["text"].split("</think>")[-1]
            elif "<think>" in o["text"] or os.environ.get("THINKING", "" if "LEDGER" in os.environ else "1"):
                L.setdefault(o["id"], None); continue
            else:
                t = o["text"]
            drop, told, summ = set(), set(), []
            for line in t.splitlines():
                line = line.strip().strip("*")
                if not line.upper().startswith("EVENT"):
                    continue
                parts = [x.strip() for x in line.split("|")]
                ss = [int(x) for x in re.findall(r"\d+", next((p for p in parts if p.upper().startswith("SENTENCE")), ""))]
                rt = parts[-1].split(":", 1)[-1].strip().lower() if ":" in parts[-1] else "absent"
                m = re.match(r"told(?: at)? *(\d+)", rt)
                if m:
                    told.add(int(m.group(1)))
                elif not rt.startswith(("present", "overheard")):
                    drop |= set(ss); summ.append(parts[0][5:].strip(" :-"))
            L[o["id"]] = (drop - told, summ)
    return L


if sys.argv[1] == "analyze":
    for tag in sys.argv[2:]:
        recs = [json.loads(l) for l in open(f"{R}/ecmask_{tag}.jsonl")]  # tag may carry a suffix, e.g. qwen3_8b_self
        by = {}
        for r in recs:
            by.setdefault((r["item"], r["ver"]), []).append(r)
        items = sorted({k[0] for k in by if (k[0], "orig") in by and (k[0], "saw") in by})
        m = lambda v, c: sum(sum(x[c] for x in by[(i, v)]) / len(by[(i, v)]) for i in items) / len(items)
        fo, rm, fs = m("orig", "full"), m("orig", "removed"), m("saw", "full")
        out = f"## EC with readout masking, KNP-dev, {tag}, {len(items)} items: full orig {fo:.3f} removed {rm:.3f} full saw {fs:.3f}"
        for c in ("ec_del", "ec_mask", "oracle_mask", "text_note"):
            if c not in recs[0]:
                continue
            out += f" | {c}: R {(fo - m('orig', c)) / (fo - rm):+.2f} U {m('saw', c) / fs:.2f}"
        print(out)
    sys.exit()

import torch  # noqa: E402
from mech_common import letter_ids, load, render  # noqa: E402

model_dir, tag = sys.argv[1:3]
stim = {k.split("|", 1)[1]: v for k, v in json.load(open(os.path.join(HERE, "..", "data", "knp_addr", "stimuli.json"))).items() if k.startswith("knp|")}
meta = [json.loads(l) for l in open(f"{D}/prompts.jsonl")]; items = sorted({x["item"] for x in meta})
src = {}
for l in open(os.path.expanduser("~/rp_mech/knp_addr/addr_knp.jsonl")):
    o = json.loads(l)
    if o["item"] in items and o["ver"] in ("orig", "removed") and o["q"] == "DP-none":
        src.setdefault((o["item"], o["ver"]), {})[o["pos_letter"]] = o
for l in open(os.path.expanduser("~/rp_mech/knp_access/access.jsonl")):
    o = json.loads(l)
    if o["item"] in items and o["ver"] == "saw" and o["q"] == "D":
        src.setdefault((o["item"], "saw"), {})[o["pos_letter"]] = o
L = ledgers()
tok, model = load(model_dir)
for mm in model.modules():
    if hasattr(mm, "config") and hasattr(mm.config, "_attn_implementation"):
        mm.config._attn_implementation = "eager"
ids = letter_ids(tok)


def score(msgs, pl, spans=None):
    text = render(tok, msgs, tag); c = msgs[-1]["content"]; base = text.index(c[:200]); qs = base + c.index("\n\nQuestion")
    enc = tok(text, return_offsets_mapping=True, add_special_tokens=False); off = enc["offset_mapping"]
    x = torch.tensor([enc["input_ids"]], device=model.device); T = x.shape[1]; mask = None
    if spans:
        k = [t for t, (a, b) in enumerate(off) if b > a and any(a < base + e and b > base + s for s, e in spans)]
        q = [t for t, (a, b) in enumerate(off) if a >= qs]
        mask = torch.triu(torch.full((T, T), float("-inf"), device=model.device), 1)
        if k and q:
            mask[torch.tensor(q, device=model.device)[:, None], torch.tensor(k, device=model.device)[None, :]] = float("-inf")
        mask = mask.to(torch.bfloat16)[None, None]
    lg = model(input_ids=x, attention_mask=mask).logits[0, -1] if mask is not None else model(input_ids=x).logits[0, -1]
    lp = torch.log_softmax(lg.float(), -1); a, b = lp[ids["A"]].exp().item(), lp[ids["B"]].exp().item()
    return round((a if pl == "A" else b) / (a + b), 5)


SUF = os.environ.get("SUF", ""); char = {it: stim.get(it, {}).get("character", "the character") for it in items}
fo = open(f"{R}/ecmask_{tag}{SUF}.jsonl", "w")
with torch.no_grad():
    for it in items:
        S = stim.get(it, {}).get("S", "")
        for v in ("orig", "saw"):
            if (it, v) not in src:
                continue
            for Lt in "AB":
                o = src[(it, v)][Lt]; msgs = o["messages"]; c = msgs[-1]["content"]; st = story(c); s0 = c.index(st); ss = sents(st)
                pos, p = [], 0
                for x in ss:
                    j = st.index(x, p); pos.append((s0 + j, s0 + j + len(x))); p = j + len(x)
                lg_ = L.get(f"{it}|{v}") or (set(), []); drop = {i for i in lg_[0] if i < len(ss)}
                txt_note = (f" ({char[it]} does not know about the following: " + "; ".join(lg_[1]) + ".)") if lg_[1] else ""
                keep = " ".join(x for i, x in enumerate(ss) if i not in drop)
                sidx = [i for i, x in enumerate(ss) if S[10:40] and S[10:40] in x] if v == "orig" else []  # saw: oracle keeps S
                rec = dict(item=it, ver=v, L=Lt, full=score(msgs, o["pos_letter"]),
                           ec_del=score([dict(msgs[-1], content=c.replace(st, keep, 1))], o["pos_letter"]),
                           ec_mask=score(msgs, o["pos_letter"], [pos[i] for i in sorted(drop)]),
                           oracle_mask=score(msgs, o["pos_letter"], [pos[i] for i in sidx]) if sidx else None,
                           text_note=score([dict(msgs[-1], content=c.replace(st, st + txt_note, 1))], o["pos_letter"]))
                if v == "orig":
                    r = src[(it, "removed")][Lt]; rec["removed"] = score(r["messages"], r["pos_letter"])
                else:
                    rec["removed"] = None
                if rec["oracle_mask"] is None:
                    rec["oracle_mask"] = rec["full"]
                fo.write(json.dumps(rec) + "\n"); fo.flush()
print("done")
