"""Blind audit with a closed frontier model through an OpenAI-compatible chat API (one auditor per run).
Default: StepFun step-5-preview (key in ~/.config/stepfun_api_key).  A second auditor is configured by environment:
  AUDIT_URL (chat-completions endpoint), AUDIT_MODEL, AUDIT_KEY_FILE (file holding the key; the key is never printed).
Parses the final "ANSWER: X" line.  Resumable; concurrency CONC (default 8).
usage: [AUDIT_URL=... AUDIT_MODEL=... AUDIT_KEY_FILE=...] api_audit.py SET TAG [N]   (SET in men/act/T; ~/rp_mech/audit)"""
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

D = os.path.expanduser(os.environ.get("AUDIT_DIR", "~/rp_mech/audit"))
s, tag = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
URL = os.environ.get("AUDIT_URL", "https://api.stepfun.com/step_plan/v1/chat/completions")
MODEL = os.environ.get("AUDIT_MODEL", "step-5-preview")
KEY = open(os.path.expanduser(os.environ.get("AUDIT_KEY_FILE", "~/.config/stepfun_api_key"))).read().strip()
rows = [json.loads(l) for l in open(f"{D}/{s}.jsonl")][:N]
out = f"{D}/runs/{s}_{tag}.jsonl"; os.makedirs(f"{D}/runs", exist_ok=True)
done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set()


def call(r):
    body = json.dumps({"model": MODEL, "messages": r["messages"], "max_tokens": 6000, "temperature": 0}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(URL, data=body, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
            txt = json.load(urllib.request.urlopen(req, timeout=600))["choices"][0]["message"].get("content") or ""
            m = re.findall(r"ANSWER:\s*\**\s*(YES|NO|A|B|C)\b", txt, re.I)
            return dict(id=r["id"], answer=m[-1].upper() if m else None, tail=txt[-300:])
        except Exception as e:  # rate limit / transient
            time.sleep(5 * (attempt + 1)); err = str(e)[:100]
    return dict(id=r["id"], answer=None, tail="ERROR " + err)


todo = [r for r in rows if r["id"] not in done]
print(len(rows), "items,", len(todo), "to do", flush=True)
with open(out, "a") as fo, ThreadPoolExecutor(int(os.environ.get("CONC", "8"))) as ex:
    for res in ex.map(call, todo):
        fo.write(json.dumps(res, ensure_ascii=False) + "\n"); fo.flush()
print("done", out)
