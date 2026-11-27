"""EC-ledger (METHOD_PROTOCOL.md v2, section 4): one structured extraction per story -> event / witness ledger shared by
all characters -> deterministic per-character view.  Only segments that state the content of an event the character
does not know are deleted; every other segment (background) is kept by construction.

stages
  prompts SPLIT                 : ~/rp_mech/method/SPLIT/ledger_in.jsonl (one row per story)
  api SPLIT                     : step-5 extraction (concurrency 8, resumable) -> runs/ledger_step5.jsonl {id, text}
  (or gen_think.py with Qwen3-32B on ledger_in.jsonl -> runs/ledger_q32.jsonl)
  judge SPLIT LTAG              : parse runs/ledger_LTAG.jsonl, apply the rules -> runs/judge_ledger_LTAG.jsonl (lpA = log P(keep)),
                                  so that `method_mv.py ec SPLIT ledger_LTAG` builds the EC prompts and scores the judge
Rules: a character knows an event iff their route is present, overheard or told; for absent / topic_only the event's
content segments are deleted.  A segment where the character is told the event is never deleted for that character.
Parse failures keep the whole story (logged).
usage: method_ledger.py prompts|api|judge SPLIT [LTAG]"""
import json
import math
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

MV = os.path.expanduser("~/rp_mech/mv")
stage, split = sys.argv[1], sys.argv[2]
D = os.path.expanduser(f"~/rp_mech/method/{split}")
SP = json.load(open(f"{MV}/mv_split.json"))["stories"]
STORIES = [s for s in (json.loads(l) for l in open(f"{MV}/mv_clean.jsonl")) if SP[s["id"]] == split]
KNOWS = {"present", "overheard", "told"}

ASK = """You will build a knowledge ledger for the story below: for every character, which events they know about.

Story (numbered segments):
{story}

Characters: {chars}

Task:
1. List the SECRET EVENTS: things that happen or are said in the story that at least one of the listed characters does not
   witness. Ignore general background, setting, and events every listed character witnesses.
2. For each secret event give
   - "summary": one line;
   - "segments": the numbers of ALL segments that state its specific content (where it happens, and any later segment where
     someone retells it);
   - "access": for EVERY listed character, one of
       "present"    - in the scene, sees or hears it,
       "overheard"  - not addressed but hears it (through a wall, a phone speaker, the next table),
       "told"       - absent, but a later segment shows them being told the specific content (give that segment as "at"),
       "topic_only" - learns only THAT something happened, not WHAT,
       "absent"     - does not witness it and is never told.
   Decide from the text alone: a character who left earlier, went to sleep, or is elsewhere is absent even if the event
   segment does not mention them.
Output format: one line per secret event, nothing else (no JSON, no commentary):
EVENT <summary> | SEGMENTS 3, 10 | Name1: present | Name2: told at 9 | Name3: absent
Every line must list every character with one of: present, overheard, told at <segment>, topic_only, absent.
End with the line END."""

if stage == "prompts":
    with open(f"{D}/ledger_in.jsonl", "w") as f:
        for s in STORIES:
            story = "\n".join(f"[{g['sid']}] {g['text']}" for g in s["segments"])
            f.write(json.dumps(dict(id=s["id"], messages=[{"role": "user", "content": ASK.format(story=story, chars=", ".join(s["characters"]))}]),
                               ensure_ascii=False) + "\n")
    print("ledger prompts", len(STORIES))

elif stage == "api":
    URL = "https://api.stepfun.com/step_plan/v1/chat/completions"
    KEY = open(os.path.expanduser("~/.config/stepfun_api_key")).read().strip()
    out = f"{D}/runs/ledger_step5.jsonl"
    rows = [json.loads(l) for l in open(f"{D}/ledger_in.jsonl")]
    done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set()
    todo = [r for r in rows if r["id"] not in done]

    def call(r):
        data = json.dumps({"model": "step-5-preview", "messages": r["messages"], "max_tokens": 4000, "temperature": 0}).encode()
        for a in range(5):
            try:
                req = urllib.request.Request(URL, data=data, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
                return dict(id=r["id"], text=json.load(urllib.request.urlopen(req, timeout=600))["choices"][0]["message"].get("content") or "")
            except Exception:
                time.sleep(5 * (a + 1))
        return dict(id=r["id"], text="")
    with open(out, "a") as fo, ThreadPoolExecutor(8) as ex:
        for k, r in enumerate(ex.map(call, todo)):
            fo.write(json.dumps(r, ensure_ascii=False) + "\n"); fo.flush()
    print("done", len(todo))

elif stage == "judge":
    lt = sys.argv[3]
    L = {}
    for l in open(f"{D}/runs/ledger_{lt}.jsonl"):
        o = json.loads(l); t = o["text"].split("</think>")[-1]
        evs = []
        for line in t.splitlines():
            line = line.strip().strip("*")
            if not line.upper().startswith("EVENT"):
                continue
            parts = [x.strip() for x in line.split("|")]
            segs = [int(x) for x in re.findall(r"\d+", next((p for p in parts if p.upper().startswith("SEGMENT")), ""))]
            acc = {}
            for p in parts[1:]:
                if ":" in p and not p.upper().startswith("SEGMENT"):
                    nm, rt = p.split(":", 1); rt = rt.strip().lower()
                    m = re.match(r"told(?: at)? *(\d+)", rt)
                    acc[nm.strip()] = {"route": "told", "at": m.group(1)} if m else {"route": rt.split()[0] if rt else "absent"}
            evs.append({"segments": segs, "access": acc})
        L[o["id"]] = evs or None
    bad = 0; n = 0
    with open(f"{D}/runs/judge_ledger_{lt}.jsonl", "w") as f:
        for s in STORIES:
            ev = L.get(s["id"])
            if ev is None:
                bad += 1
            for c in sorted({q["character"] for q in s["probes"]}):
                drop = set()
                for e in ev or []:
                    a = (e.get("access") or {}).get(c, {}) or {}
                    if a.get("route", "absent") not in KNOWS:
                        drop |= {int(x) for x in e.get("segments", []) if str(x).lstrip("-").isdigit()}
                for e in ev or []:  # never delete the segment where c is told
                    a = (e.get("access") or {}).get(c, {}) or {}
                    if a.get("route") == "told" and str(a.get("at", "")).isdigit():
                        drop.discard(int(a["at"]))
                for g in s["segments"]:
                    p = 1e-6 if g["sid"] in drop else 1 - 1e-6
                    f.write(json.dumps(dict(id=f"{s['id']}|{c}|{g['sid']}", lpA=math.log(p), lpB=math.log(1 - p))) + "\n"); n += 1
    print(f"ledger {lt}: {len(STORIES)} stories, {bad} unparsed (kept whole), {n} segment judgments")
