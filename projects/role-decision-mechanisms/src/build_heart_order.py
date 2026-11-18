"""E31: is the character's own experience under-used partly because it comes BEFORE the situation?  (HEART-Bench;
E20: memories add 0.00-0.03 to four-option decisions although the same memories let models identify their own value
logic.  E27c-E30 found decisions absorb qualifiers that come AFTER the information much better than before.)
For the same E1/E20 four-option prompts (both rotations), move the background block after the situation, right before
the question:
  nomem, mem_pre (= mem_sheet), mem_post, profile_pre (= profile_sheet), profile_post
Measure: accuracy gain over nomem.
usage: build_heart_order.py OUT_DIR -> OUT_DIR/order.jsonl (score with score_abcd.py, MAXLEN 8192)"""
import json
import sys

out = sys.argv[1]
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
Q = "\n\nWhich of these responses is most like what you would do?\n"
n = 0
with open(f"{out}/order.jsonl", "w") as fo:
    for r in rows:
        if r["cond"] not in ("nomem", "mem_sheet", "profile_sheet"):
            continue
        c = r["messages"][0]["content"]
        new = {"nomem": "nomem", "mem_sheet": "mem_pre", "profile_sheet": "profile_pre"}[r["cond"]]
        fo.write(json.dumps(dict(r, id=f"{r['qid']}|{new}|{r['rot']}", cond=new)) + "\n"); n += 1
        if r["cond"] == "nomem":
            continue
        i = c.index("\n\nSituation (")
        head_end = c.index("\n\n")  # end of "You are a ..." line
        intro, block, rest = c[:head_end], c[head_end:i].strip(), c[i:]
        sit, q = rest.split(Q)
        post = f"{intro}{sit}\n\n{block}{Q}{q}"
        assert len(post) == len(c) or abs(len(post) - len(c)) < 10, (len(post), len(c))
        fo.write(json.dumps(dict(r, id=f"{r['qid']}|{new.replace('pre', 'post')}|{r['rot']}", cond=new.replace("pre", "post"),
                                 messages=[{"role": "user", "content": post}])) + "\n"); n += 1
print("ok", n)
