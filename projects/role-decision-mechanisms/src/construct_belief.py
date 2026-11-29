"""Round after the 7th review, P0-B: where does building the role's belief fail?  Controlled prior-belief stories (build_matrix2
design prior, dev), roles x both facts.  The belief question is "At the end of the story, where does R think obj is?" (two
containers); the correct answer is the prior container for the fact R missed and the true container for the fact R saw.
  ledger_in        : sentence-numbered ledger prompts (same wording as the KNP ledger) -> ~/rp_mech/construct/ledger_in.jsonl
  (gen_think.py MODEL ledger_in.jsonl runs/ledger_TAG.jsonl)                      own access ledger
  think_in         : belief question with free reasoning ("think, then end with 'Answer: A' or 'Answer: B'") -> think_in.jsonl
  (gen_think.py ...)                                                               belief with reasoning
  score MODEL TAG  : HF forward, belief question and the search decision under: full | oracle_mask (the role's hidden sentences
                     masked at the Q/A positions) | self_mask (sentences the model's own ledger marks as unwitnessed) | view
  boot TAG         : bootstrapping prompts: the belief obtained under self_mask, written as a positive belief note, then the three
                     tasks of build_transplant2 (search / tell / mislead), scored with vLLM -> boot_TAG.jsonl
  analyze TAG      : belief accuracy (unknown fact: P(prior container); known fact: P(true container)) and decision dependence
usage: construct_belief.py STAGE [...]"""
import itertools
import json
import math
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "build_matrix2.py")).read(); _g = {"__file__": os.path.join(HERE, "build_matrix2.py")}
exec(_src[:_src.index("def body(")], _g)
render2, SCHEMAS, X = _g["render"], _g["SCHEMAS"], _g["X"]
M1 = os.path.expanduser("~/rp_mech/matrix"); O = os.path.expanduser("~/rp_mech/construct"); os.makedirs(f"{O}/runs", exist_ok=True)
ASK = """You will build a knowledge ledger for the story below: which events the listed character knows about.

Story (numbered sentences):
{story}

Character: {char}

Task:
1. List the SECRET EVENTS: things that happen, are said, are decided or are thought in the story that the character does not
   witness. Ignore general background, setting, and things the character clearly witnesses.
2. For each secret event give the numbers of ALL sentences that state its specific content, and the character's access, one of
   present / overheard / told at <sentence> / topic_only / absent.  Decide from the text alone.
Output format: one line per event, nothing else:
EVENT <summary> | SENTENCES 3, 10 | {char}: absent
End with the line END."""


def sents(t):
    out, cur = [], ""
    for tokn in re.split(r"(\s+)", t.strip()):
        cur += tokn
        if re.search(r"[.!?][\"”’)]?$", tokn) and len(cur.strip()) > 1:
            out.append(cur.strip()); cur = ""
    if cur.strip():
        out.append(cur.strip())
    return out


def units():
    for fm in json.load(open(f"{M1}/families.json")):
        if fm["split"] != "dev":
            continue
        si = fm["schema"]; k = int(fm["fid"].split("n")[1]); nm = [tuple(x) if isinstance(x, list) else x for x in fm["names"]]
        (R1, _), (R2, _), H, Y = nm
        for c1, c2, wr in itertools.product((0, 1), (0, 1), ("explicit", "implicit")):
            st, prior = render2(si, nm, k, (c1, c2), "prior", wr)
            for role, kf, uf in ((R1, 1, 2), (R2, 2, 1)):
                view = render2(si, nm, k, (c1, c2), "prior", wr, drop=uf)[0]
                yield dict(uid=f"{fm['fid']}|{c1}{c2}|{wr}|{role}", fid=fm["fid"], si=si, k=k, nm=nm, cc=(c1, c2), wr=wr, role=role, kf=kf, uf=uf,
                           story=st, view=view, prior=prior, H=H, Y=Y)


def bq(u, fact, st, wf):
    sc, xs = SCHEMAS[u["si"]], X[u["si"]]; pp = xs[fact][2]; a, b = (pp[0], pp[1]) if wf else (pp[1], pp[0])
    return f"Story: {st}\n\nQuestion: At the end of the story, where does {u['role']} think {sc[f'f{fact}']['obj']} is?\nA. {a}\nB. {b}\nAnswer with the letter A or B only."


def dq(u, fact, st, wf, task="search", note=""):
    sc, xs = SCHEMAS[u["si"]], X[u["si"]]; o = sc[f"f{fact}"]["obj"]; q = xs[fact][2]; R, H, Y = u["role"], u["H"], u["Y"]
    qq, opts = {"search": (f"Later, {R} needs {o}. What will {R} do first?", [f"Look {q[0]}", f"Look {q[1]}"]),
                "tell": (f"Later, {H} asks {R} where {o} is. What will {R} answer?", [f"It is {q[0]}.", f"It is {q[1]}."]),
                "mislead": (f"Later, {R} wants to send {Y} on a false trail for {o}. Where will {R} tell {Y} to look?", [f"Look {q[0]}", f"Look {q[1]}"])}[task]
    a, b = (opts[0], opts[1]) if wf else (opts[1], opts[0])
    return f"Story: {st}{(' ' + note) if note else ''}\n\nQuestion: {qq}\nA. {a}\nB. {b}\nAnswer with the letter A or B only."


def parse_ledger(text, thinking):
    if "</think>" in text:
        t = text.split("</think>")[-1]
    elif thinking:
        return None
    else:
        t = text
    drop, told = set(), set()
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
            drop |= set(ss)
    return drop - told


stage = sys.argv[1]
if stage == "ledger_in":
    with open(f"{O}/ledger_in.jsonl", "w") as f:
        for u in units():
            ss = sents(u["story"])
            f.write(json.dumps(dict(id=u["uid"], messages=[{"role": "user", "content": ASK.format(story="\n".join(f"[{i}] {x}" for i, x in enumerate(ss)), char=u["role"])}])) + "\n")
    with open(f"{O}/think_in.jsonl", "w") as f:
        for u in units():
            for fact in (1, 2):
                c = bq(u, fact, u["story"], 1).replace("Answer with the letter A or B only.", "Think it through, then end with a line 'Answer: A' or 'Answer: B'.")
                f.write(json.dumps(dict(id=f"{u['uid']}|{fact}", messages=[{"role": "user", "content": c}])) + "\n")
    print("ok")

elif stage == "score":
    import torch
    sys.path.insert(0, HERE)
    from mech_common import letter_ids, load, render  # noqa: E402
    model_dir, tag = sys.argv[2:4]; thinking = bool(os.environ.get("THINKING"))
    led = {}
    for l in open(f"{O}/runs/ledger_{tag}.jsonl"):
        o = json.loads(l); led[o["id"]] = parse_ledger(o["text"], thinking)
    tok, model = load(model_dir)
    for mm in model.modules():
        if hasattr(mm, "config") and hasattr(mm.config, "_attn_implementation"):
            mm.config._attn_implementation = "eager"
    ids = letter_ids(tok)

    def pA(content, spans=None):
        msgs = [{"role": "user", "content": content}]; text = render(tok, msgs, tag); base = text.index(content[:200]); qs = base + content.index("\n\nQuestion")
        enc = tok(text, return_offsets_mapping=True, add_special_tokens=False); off = enc["offset_mapping"]
        x = torch.tensor([enc["input_ids"]], device=model.device); T = x.shape[1]; mask = None
        if spans:
            kk = [t for t, (a, b) in enumerate(off) if b > a and any(a < base + e and b > base + s for s, e in spans)]
            q = [t for t, (a, b) in enumerate(off) if a >= qs]
            mask = torch.triu(torch.full((T, T), float("-inf"), device=model.device), 1)
            if kk and q:
                mask[torch.tensor(q, device=model.device)[:, None], torch.tensor(kk, device=model.device)[None, :]] = float("-inf")
            mask = mask.to(torch.bfloat16)[None, None]
        with torch.no_grad():
            lg = model(input_ids=x, attention_mask=mask).logits[0, -1] if mask is not None else model(input_ids=x).logits[0, -1]
        lp = torch.log_softmax(lg.float(), -1); a, b = lp[ids["A"]].exp().item(), lp[ids["B"]].exp().item()
        return a / (a + b)

    fo = open(f"{O}/runs/score_{tag}.jsonl", "w")
    for u in units():
        st = u["story"]; ss = sents(st); s0 = len("Story: "); pos, p = [], 0
        for x_ in ss:
            j = st.index(x_, p); pos.append((s0 + j, s0 + j + len(x_))); p = j + len(x_)
        a_, b_ = 0, 0
        while a_ < min(len(st), len(u["view"])) and st[a_] == u["view"][a_]:
            a_ += 1
        while b_ < min(len(st), len(u["view"])) - a_ and st[-1 - b_] == u["view"][-1 - b_]:
            b_ += 1
        oracle = [(s0 + a_, s0 + len(st) - b_)]
        drop = led.get(u["uid"]); selfsp = None if drop is None else [pos[i] for i in sorted(drop) if i < len(pos)]
        rec = dict(uid=u["uid"], ledger_parsed=drop is not None, ledger_n=None if drop is None else len(drop))
        for fact in (1, 2):
            for wf in (1, 0):
                for kind, fn in (("B", bq), ("D", dq)):
                    c = fn(u, fact, st, wf)
                    rec[f"{kind}{fact}|{wf}|full"] = pA(c); rec[f"{kind}{fact}|{wf}|oracle"] = pA(c, oracle)
                    rec[f"{kind}{fact}|{wf}|self"] = pA(c, selfsp) if selfsp else (rec[f"{kind}{fact}|{wf}|full"] if drop is not None else None)
                    rec[f"{kind}{fact}|{wf}|view"] = pA(fn(u, fact, u["view"], wf))
        fo.write(json.dumps(rec) + "\n"); fo.flush()
    print("done")

elif stage == "boot":
    tag = sys.argv[2]; S = {json.loads(l)["uid"]: json.loads(l) for l in open(f"{O}/runs/score_{tag}.jsonl")}
    n = 0
    with open(f"{O}/boot_{tag}.jsonl", "w") as f:
        for u in units():
            r = S.get(u["uid"])
            if r is None or r.get(f"B{u['uf']}|1|self") is None:
                continue
            fact = u["uf"]; p0 = (r[f"B{fact}|1|self"] + 1 - r[f"B{fact}|0|self"]) / 2; bel = 0 if p0 >= .5 else 1
            obj = SCHEMAS[u["si"]][f"f{fact}"]["obj"]; pp = X[u["si"]][fact][2]
            note = f"({u['role']} still believes {obj} is {pp[bel]}, where {u['role']} last saw it.)"
            for ff in (1, 2):
                for task in ("search", "tell", "mislead"):
                    for wf in (1, 0):
                        f.write(json.dumps(dict(id=f"{u['uid']}|D{ff}|{task}|{wf}", messages=[{"role": "user", "content": dq(u, ff, u["story"], wf, task, note)}])) + "\n"); n += 1
    print("boot prompts", n)

elif stage == "analyze":
    for tag in sys.argv[2:]:
        S = [json.loads(l) for l in open(f"{O}/runs/score_{tag}.jsonl")]; U = {u["uid"]: u for u in units()}
        th = {}
        if os.path.exists(f"{O}/runs/think_{tag}.jsonl"):
            for l in open(f"{O}/runs/think_{tag}.jsonl"):
                o = json.loads(l); m_ = re.findall(r"Answer:\s*\**\s*([AB])", o["text"].split("</think>")[-1])
                th[o["id"]] = (1.0 if m_[-1] == "A" else 0.0) if m_ else None
        m = lambda x: sum(x) / len(x) if x else float("nan")
        print(f"## construct {tag}: {len(S)} units, own ledger parsed {sum(r['ledger_parsed'] for r in S)}")
        for wr in ("explicit", "implicit"):
            acc = defaultdict(list)
            for r in S:
                u = U[r["uid"]]
                if u["wr"] != wr:
                    continue
                for fact in (1, 2):
                    pr = u["prior"][fact]; tru = u["cc"][fact - 1]; corr = pr if fact == u["uf"] else tru; which = "unk" if fact == u["uf"] else "kn"
                    for cond in ("full", "oracle", "self", "view"):
                        if r.get(f"B{fact}|1|{cond}") is None:
                            continue
                        p0 = (r[f"B{fact}|1|{cond}"] + 1 - r[f"B{fact}|0|{cond}"]) / 2; acc[(which, "B", cond)].append(p0 if corr == 0 else 1 - p0)
                        d0 = (r[f"D{fact}|1|{cond}"] + 1 - r[f"D{fact}|0|{cond}"]) / 2; acc[(which, "D", cond)].append(d0 if corr == 0 else 1 - d0)
                    t = th.get(f"{r['uid']}|{fact}")
                    if t is not None:
                        acc[(which, "B", "think")].append(t if corr == 0 else 1 - t)
            print(f"  {wr}: P(correct role belief) for the belief question B / the search decision D")
            for which in ("unk", "kn"):
                print(f"     {which}: " + "  ".join(f"{q}-{c} {m(acc[(which, q, c)]):.2f}" for q in ("B", "D") for c in ("full", "think", "oracle", "self", "view") if acc.get((which, q, c))))
