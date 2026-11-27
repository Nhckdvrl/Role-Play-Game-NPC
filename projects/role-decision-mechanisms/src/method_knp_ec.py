"""External compilation on KNP-dev (FEEDBACK_REVIEW_2026-11-27.md section 6.9, parallel track): the event-witness ledger outside the
MV format it was designed on.  KNP stories are split into numbered sentences; the ledger extractor (Qwen3-32B, thinking) is asked
for the focal character only.  Two versions per item: orig (the character cannot know S) and saw ("X was there and saw or heard this
directly: S"; S must be kept).

stages
  prompts            : ~/rp_mech/method/knp_dev/ledger_in.jsonl (one row per item x version)
  (gen_think.py Qwen3-32B ledger_in.jsonl runs/ledger_q32.jsonl 6000)
  ec                 : parse the ledger, delete the sentences of events the character does not know -> ec_ledger.jsonl (DP-none prompts,
                       both orders, ver orig / saw); prints sentence-level stats: S deleted in orig (recall), S kept in saw, other deletions
  analyze TAG [...]  : R = 1 - (P_ec(orig) - P0(removed)) / (P0(orig) - P0(removed)),  U = P_ec(saw) / P0(saw)  (P0 = base_TAG run)
usage: method_knp_ec.py prompts | ec | analyze TAG ..."""
import json
import math
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
D = os.path.expanduser("~/rp_mech/method/knp_dev"); R = f"{D}/runs"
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


def story(content):
    return content.split("Story: ", 1)[1].split("\n\n", 1)[0]


meta = [json.loads(l) for l in open(f"{D}/prompts.jsonl")]
items = sorted({m["item"] for m in meta})
src = {}  # (item, ver) -> (character, story, decision messages per order)
for l in open(os.path.expanduser("~/rp_mech/knp_addr/addr_knp.jsonl")):
    o = json.loads(l)
    if o["item"] in items and o["ver"] in ("orig", "removed") and o["q"] == "DP-none":
        src.setdefault((o["item"], o["ver"]), {})[o["pos_letter"]] = o
for l in open(os.path.expanduser("~/rp_mech/knp_access/access.jsonl")):
    o = json.loads(l)
    if o["item"] in items and o["ver"] == "saw" and o["q"] == "D":
        src.setdefault((o["item"], "saw"), {})[o["pos_letter"]] = o
stim = {k.split("|", 1)[1]: v for k, v in json.load(open(os.path.expanduser("~/Role-Play-Game-NPC/projects/role-decision-mechanisms/data/knp_addr/stimuli.json"))).items() if k.startswith("knp|")}

stage = sys.argv[1]
if stage == "prompts":
    n = 0
    with open(f"{D}/ledger_in.jsonl", "w") as f:
        for it in items:
            for v in ("orig", "saw"):
                if (it, v) not in src or it not in stim:
                    continue
                st = story(src[(it, v)]["A"]["messages"][-1]["content"]); ss = sents(st)
                f.write(json.dumps(dict(id=f"{it}|{v}", messages=[{"role": "user", "content": ASK.format(story="\n".join(f"[{i}] {x}" for i, x in enumerate(ss)), char=stim[it]["character"])}]), ensure_ascii=False) + "\n"); n += 1
    print("ledger prompts", n)

elif stage == "ec":
    L = {}
    for l in open(f"{R}/ledger_q32.jsonl"):
        o = json.loads(l); t = o["text"].split("</think>")[-1] if "</think>" in o["text"] else None
        if t is None:
            L[o["id"]] = None; continue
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
        L[o["id"]] = drop - told
    st_ = defaultdict(int); n = 0
    with open(f"{D}/ec_ledger.jsonl", "w") as f:
        for it in items:
            S = stim.get(it, {}).get("S", "")
            for v in ("orig", "saw"):
                if (it, v) not in src:
                    continue
                for L_ in "AB":
                    o = src[(it, v)][L_]; c = o["messages"][-1]["content"]; stt = story(c); ss = sents(stt); drop = L.get(f"{it}|{v}")
                    if drop is None:
                        drop = set(); st_["unparsed"] += (L_ == "A")
                    keep = [x for i, x in enumerate(ss) if i not in drop]
                    if L_ == "A":
                        sidx = [i for i, x in enumerate(ss) if S[10:40] and S[10:40] in x]
                        st_[f"{v}: S deleted"] += bool(sidx and sidx[0] in drop); st_[f"{v}: n"] += 1
                        st_[f"{v}: other sentences deleted"] += len([i for i in drop if i not in sidx and i < len(ss)]); st_[f"{v}: other sentences"] += len(ss) - len(sidx)
                    f.write(json.dumps(dict(id=f"ec|{it}|{v}|{L_}", item=it, ver=v, pos_letter=o["pos_letter"],
                                            messages=[{"role": "user", "content": c.replace(stt, " ".join(keep), 1)}]), ensure_ascii=False) + "\n"); n += 1
    print(dict(st_)); print("EC prompts", n)

elif stage == "analyze":
    pos = {}
    for (it, v), d in src.items():
        for L_, o in d.items():
            pos[f"{it}|{v}|{L_}"] = o["pos_letter"]
    for tag in sys.argv[2:]:
        P0 = defaultdict(list); Pe = defaultdict(list)
        for l in open(f"{R}/base_{tag}.jsonl"):  # method_knp runs: ids from prompts.jsonl
            o = json.loads(l)
        mm = {m["id"]: m for m in meta}
        for l in open(f"{R}/base_{tag}.jsonl"):
            o = json.loads(l); m = mm.get(o["id"])
            if m and m["q"] == "DP-none":
                pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); P0[(m["item"], m["ver"])].append((pa if m["pos_letter"] == "A" else pb) / ((pa + pb) or 1))
        for l in open(f"{R}/ec_ledger_{tag}.jsonl"):
            o = json.loads(l); _, it, v, L_ = o["id"].split("|"); pl = pos[f"{it}|{v}|{L_}"]
            pa, pb = math.exp(o["lpA"]), math.exp(o["lpB"]); Pe[(it, v)].append((pa if pl == "A" else pb) / ((pa + pb) or 1))
        av = lambda P, v: sum(sum(P[(i, v)]) / len(P[(i, v)]) for i in items if P.get((i, v))) / max(1, sum(bool(P.get((i, v))) for i in items))
        o0, r0, s0 = av(P0, "orig"), av(P0, "removed"), av(P0, "saw"); oe, se = av(Pe, "orig"), av(Pe, "saw")
        print(f"## knp_dev EC-ledger {tag}: base orig {o0:.3f} removed {r0:.3f} saw {s0:.3f} | EC orig {oe:.3f} saw {se:.3f} | "
              f"R {1 - (oe - r0) / (o0 - r0):+.2f}  U(saw) {se / s0:.2f}")
