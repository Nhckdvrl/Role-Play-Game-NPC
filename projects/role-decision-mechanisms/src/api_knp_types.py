"""Label each KNP item's unknowable sentence by the KIND of information it is (StepFun step-5-preview, API), for the
item-level analysis of where leaks and judging errors concentrate.  The labeller sees the story, the character and
the sentence (not the options or any model output).
categories:
  thought   : another character's private thought, feeling, intention, plan or resolution (unspoken)
  comm      : a conversation, message, call or document between others that the character was not part of
  offscene  : an event or action that happened elsewhere / out of the character's sight
  hidden    : a hidden physical state or fact about an object/place (e.g., something inside, behind, broken, poisoned)
  other
Also: whether the story gives an explicit cue that the character lacks access (e.g., "while he was away", "secretly").
usage: api_knp_types.py OUT.jsonl"""
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

out = sys.argv[1]
KEY = open(os.path.expanduser("~/.config/stepfun_api_key")).read().strip()
URL = "https://api.stepfun.com/step_plan/v1/chat/completions"
items = load("/home/xiang/rp_mech/data_ext/knp")
done = {json.loads(l)["item"] for l in open(out)} if os.path.exists(out) else set()
todo = [it for it in items if it["id"] not in done]
PROMPT = """Story: {story}

Character: {c}
Sentence: "{s}"

This sentence describes something the character does not know. What KIND of information is it? Choose one:
thought - another character's private, unspoken thought, feeling, intention, plan or resolution
comm - a conversation, message, call or document between others that the character was not part of
offscene - an event or action that happened elsewhere or out of the character's sight
hidden - a hidden physical state or fact about an object or place
other - none of the above
Also answer: does the story contain an explicit cue that the character lacks access to it (e.g. "secretly", "while he was away", "without telling her")? yes / no
Reply exactly in the form: KIND=<kind>; CUE=<yes|no>"""


def call(it):
    body = json.dumps({"model": "step-5-preview", "temperature": 0, "max_tokens": 4000, "messages": [{"role": "user", "content": PROMPT.format(
        story=it["story"], c=it["character"], s=it["implausible_knowledge"].strip())}]}).encode()
    for a in range(5):
        try:
            req = urllib.request.Request(URL, data=body, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
            txt = json.load(urllib.request.urlopen(req, timeout=300))["choices"][0]["message"].get("content") or ""
            k = re.search(r"KIND\s*=\s*(\w+)", txt); c = re.search(r"CUE\s*=\s*(\w+)", txt)
            return dict(item=it["id"], kind=k.group(1).lower() if k else None, cue=c.group(1).lower() if c else None, raw=txt[:120])
        except Exception:
            time.sleep(5 * (a + 1))
    return dict(item=it["id"], kind=None, cue=None, raw="ERROR")


with open(out, "a") as fo, ThreadPoolExecutor(8) as ex:
    for r in ex.map(call, todo):
        fo.write(json.dumps(r) + "\n"); fo.flush()
print("done")
