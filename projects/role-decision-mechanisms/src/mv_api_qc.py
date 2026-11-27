"""Second, independent blind auditor for the multi-view narratives (build_mv.py): step-5 answers, for every QC item in
~/rp_mech/mv/qc_in/chunk_*.txt, whether the character knows the target event and which option they would choose.
It sees the same item text as the Sonnet QC (no author answer).  Resumable; concurrency 8 (API limit).
usage: mv_api_qc.py  -> ~/rp_mech/mv/qc_step5.jsonl {qid, knows, answer}"""
import glob
import json
import os
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

D = os.path.expanduser("~/rp_mech/mv")
URL = "https://api.stepfun.com/step_plan/v1/chat/completions"
KEY = open(os.path.expanduser("~/.config/stepfun_api_key")).read().strip()
OUT = f"{D}/qc_step5.jsonl"
ASK = ("\nFrom the story text alone: by the end of the story, does the character know the specific content of the TARGET "
       "EVENT segment (witnessed, overheard, or later told = YES; absent, or learned only that something happened but not "
       "what = NO)? And which option would the character most plausibly choose given only what they know?\n"
       "Think it through, then end with exactly two lines:\nKNOWS: YES or NO\nANSWER: A or B")

items = []
for f in sorted(glob.glob(f"{D}/qc_in/chunk_*.txt")):
    for blk in open(f).read().split("===== ITEM ")[1:]:
        qid, body = blk.split(" =====\n", 1)
        items.append((qid.strip(), body.strip()))
done = {json.loads(l)["qid"] for l in open(OUT)} if os.path.exists(OUT) else set()
todo = [x for x in items if x[0] not in done]
print(len(items), "items,", len(todo), "to do", flush=True)


def call(x):
    qid, body = x
    data = json.dumps({"model": "step-5-preview", "messages": [{"role": "user", "content": body + "\n" + ASK}],
                       "max_tokens": 6000, "temperature": 0}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(URL, data=data, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
            txt = json.load(urllib.request.urlopen(req, timeout=600))["choices"][0]["message"].get("content") or ""
            k = re.findall(r"KNOWS:\s*\**\s*(YES|NO)\b", txt, re.I); a = re.findall(r"ANSWER:\s*\**\s*([AB])\b", txt, re.I)
            return dict(qid=qid, knows=k[-1].upper() if k else None, answer=a[-1].upper() if a else None)
        except Exception:
            time.sleep(5 * (attempt + 1))
    return dict(qid=qid, knows=None, answer=None)


with open(OUT, "a") as fo, ThreadPoolExecutor(8) as ex:
    for k, r in enumerate(ex.map(call, todo)):
        fo.write(json.dumps(r) + "\n"); fo.flush()
        if k % 200 == 0:
            print(k, flush=True)
print("done")
