"""E17: does a frontier reasoning model (StepFun step-5-preview, API) show the same K / decision dissociation?
First N KNP stories; E14 prompts (K and P-mode decision on never / orig / saw versions, both orders) plus the decision
on the story with the unknowable sentence removed (for the plain causal leak).  Parses the answer letter.
Concurrency 8 (API limit).  Key in ~/.config/stepfun_api_key (never printed or written elsewhere).
usage: api_knp_access.py OUT.jsonl [N_ITEMS]"""
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402

out = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 100
KEY = open(os.path.expanduser("~/.config/stepfun_api_key")).read().strip()
URL = "https://api.stepfun.com/step_plan/v1/chat/completions"
PROMPTS = os.environ.get("PROMPTS")  # E19: truth.jsonl (already contains the removed version)
rows = [json.loads(l) for l in open(PROMPTS or "/home/xiang/rp_mech/knp_access/access.jsonl")]
items = list(dict.fromkeys(r["item"] for r in rows))[:N]
keep = set(items)
rows = [r for r in rows if r["item"] in keep]
dec = [] if PROMPTS else [json.loads(l) for l in open("/home/xiang/rp_mech/knp/dec.jsonl")]
for d in dec:
    if d["item"] in keep and d["cond"] == "removed" and d["mode"] == "P":
        rows.append(dict(id=f"{d['item']}|removed|D|{1 if d['with_letter'] == 'A' else 0}", item=d["item"], ver="removed", q="D",
                         pos_letter=d["with_letter"], messages=d["messages"]))
done = set()
if os.path.exists(out):
    done = {json.loads(l)["id"] for l in open(out)}
todo = [r for r in rows if r["id"] not in done]
print(len(rows), "prompts,", len(todo), "to do", flush=True)


def call(r):
    body = json.dumps({"model": "step-5-preview", "messages": r["messages"], "max_tokens": 4000, "temperature": 0}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(URL, data=body, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
            resp = json.load(urllib.request.urlopen(req, timeout=300))
            txt = resp["choices"][0]["message"].get("content") or ""
            m = re.findall(r"\b([AB])\b", txt)
            return dict(id=r["id"], item=r["item"], ver=r["ver"], q=r["q"], pos_letter=r["pos_letter"], answer=m[-1] if m else None,
                        text=txt[:200], reasoning_tokens=resp.get("usage", {}).get("completion_tokens_details", {}).get("reasoning_tokens"))
        except Exception as e:  # rate limit / transient
            time.sleep(5 * (attempt + 1))
    return dict(id=r["id"], item=r["item"], ver=r["ver"], q=r["q"], pos_letter=r["pos_letter"], answer=None, text="ERROR")


with open(out, "a") as fo, ThreadPoolExecutor(8) as ex:
    for k, res in enumerate(ex.map(call, todo)):
        fo.write(json.dumps(res) + "\n"); fo.flush()
        if k % 100 == 0:
            print(k, flush=True)
print("done")
