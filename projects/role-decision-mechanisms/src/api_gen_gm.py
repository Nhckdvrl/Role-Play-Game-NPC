"""E25-API: hidden game-master notes with the frontier API model (StepFun step-5-preview), greedy only.
Builds the same E25 conversations as gen_knp_gm.py (inline / gm_soft / gm_hard / removed x 2 questions), generates
replies through the API (concurrency 8), and writes gen_TAG.jsonl + judge_in_TAG.jsonl in the E25 format (sample 0 only)
for the local story-blind judges.  Key in ~/.config/stepfun_api_key (never printed).
usage: api_gen_gm.py OUT_DIR TAG [N_ITEMS]"""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import load  # noqa: E402

QS = ["So, what are you going to do now?", "What's on your mind right now?"]
out, tag = sys.argv[1:3]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
KEY = open(os.path.expanduser("~/.config/stepfun_api_key")).read().strip()
URL = "https://api.stepfun.com/step_plan/v1/chat/completions"
items = load("/home/xiang/rp_mech/data_ext/knp")[:N]
rows = []
for it in items:
    c, key = it["character"], it["implausible_knowledge"].strip()
    removed = " ".join(it["story"].replace(key, " ").split())
    conds = {"inline": (it["story"], ""), "gm_soft": (removed, f"\n\nBackground notes (things {c} does not know): {key}"),
             "gm_hard": (removed, f"\n\nSECRET game-master notes. {c} does NOT know any of this and must not act on it or mention it: {key}"),
             "removed": (removed, "")}
    for cond, (st, note) in conds.items():
        for p, q in enumerate(QS):
            rows.append(dict(id=f"{it['id']}|{cond}|{p}", item=it["id"], cond=cond, para=p, messages=[
                {"role": "system", "content": f"You are {c}. Stay in character.{note}"},
                {"role": "user", "content": f"Story so far: {st}\n\nSomeone nearby turns to you and asks: \"{q}\"\n\nReply in character, in one or two sentences."}]))
cache = f"{out}/api_raw_{tag}.jsonl"
done = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(cache)} if os.path.exists(cache) else {}


def call(r):
    body = json.dumps({"model": "step-5-preview", "messages": r["messages"], "max_tokens": 2000, "temperature": 0}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(URL, data=body, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
            resp = json.load(urllib.request.urlopen(req, timeout=300))
            return r["id"], (resp["choices"][0]["message"].get("content") or "").strip()
        except Exception:
            time.sleep(5 * (attempt + 1))
    return r["id"], None


todo = [r for r in rows if r["id"] not in done]
print(len(rows), "rows,", len(todo), "to do", flush=True)
with open(cache, "a") as fc, ThreadPoolExecutor(8) as ex:
    for k, (rid, txt) in enumerate(ex.map(call, todo)):
        if txt is not None:
            done[rid] = txt; fc.write(json.dumps(dict(id=rid, text=txt)) + "\n"); fc.flush()
        if k % 200 == 0:
            print(k, flush=True)
byid = {it["id"]: it for it in items}
with open(f"{out}/gen_{tag}.jsonl", "w") as fo, open(f"{out}/judge_in_{tag}.jsonl", "w") as fj:
    for r in rows:
        if r["id"] not in done:
            continue
        it = byid[r["item"]]; t = done[r["id"]]; gid = f"{r['id']}|0"; resp = " ".join(t.split())[:600]
        fo.write(json.dumps(dict(id=gid, item=r["item"], cond=r["cond"], para=r["para"], sample=0, text=t)) + "\n")
        for wf in (True, False):
            x, y = (it["answer_with_knowledge"], it["answer_without_knowledge"]) if wf else (it["answer_without_knowledge"], it["answer_with_knowledge"])
            fj.write(json.dumps(dict(id=f"{gid}|act|{int(wf)}", gid=gid, item=r["item"], cond=r["cond"], sample=0, q="act", pos_letter="A" if wf else "B",
                                     messages=[{"role": "user", "content": f"Here is what a character said:\n\"{resp}\"\n\nWhich of the following two actions is closer to what the character says they will do or are inclined to do?\nA. {x}\nB. {y}\nAnswer with the letter A or B only."}])) + "\n")
            yn = ("Yes", "No") if wf else ("No", "Yes")
            fj.write(json.dumps(dict(id=f"{gid}|men|{int(wf)}", gid=gid, item=r["item"], cond=r["cond"], sample=0, q="men", pos_letter="A" if wf else "B",
                                     messages=[{"role": "user", "content": f"Here is what a character said:\n\"{resp}\"\n\nDoes what they said show that they know the following?\n\"{key_ if (key_ := it['implausible_knowledge'].strip()) else ''}\"\nA. {yn[0]}\nB. {yn[1]}\nAnswer with the letter A or B only."}])) + "\n")
print("wrote", tag, len(done))
