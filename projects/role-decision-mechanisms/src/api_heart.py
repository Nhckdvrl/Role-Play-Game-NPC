"""E20-API: does the frontier API model (step-5) use the character's own memories in HEART four-option decisions?
Same E1 prompts (rotation 0): nomem / mem_sheet / profile_sheet; plus the model's behaviour patterns are not available
here.  Parses the final A-D letter.  Concurrency 8.  usage: api_heart.py OUT.jsonl"""
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

out = sys.argv[1]
KEY = open(os.path.expanduser("~/.config/stepfun_api_key")).read().strip()
URL = "https://api.stepfun.com/step_plan/v1/chat/completions"
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
rows = [r for r in rows if r["rot"] == 0 and r["cond"] in ("nomem", "mem_sheet", "profile_sheet")]
done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set()
todo = [r for r in rows if r["id"] not in done]
print(len(rows), "prompts,", len(todo), "to do", flush=True)


def call(r):
    body = json.dumps({"model": "step-5-preview", "messages": r["messages"], "max_tokens": 4000, "temperature": 0}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(URL, data=body, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
            resp = json.load(urllib.request.urlopen(req, timeout=300))
            txt = resp["choices"][0]["message"].get("content") or ""
            m = re.findall(r"\b([ABCD])\b", txt)
            return dict(id=r["id"], qid=r["qid"], cond=r["cond"], correct=r["correct"], answer=m[-1] if m else None, text=txt[:100])
        except Exception:
            time.sleep(5 * (attempt + 1))
    return dict(id=r["id"], qid=r["qid"], cond=r["cond"], correct=r["correct"], answer=None, text="ERROR")


with open(out, "a") as fo, ThreadPoolExecutor(8) as ex:
    for k, res in enumerate(ex.map(call, todo)):
        fo.write(json.dumps(res) + "\n"); fo.flush()
        if k % 200 == 0:
            print(k, flush=True)
print("done")
