"""E40: character development -- does a later identity CHANGE override the earlier persona (as later content corrections
do, E27c/E36), or are the two blended additively (as persona evidence is, E38)?  HEART four-option prompts; the true
profile T (whose logic defines the correct option) and another character's profile O.
  true      : "About you: T"
  other     : "About you: O"
  t_then_o  : "About you (until last year): T  But over the past year you have changed. About you now: O"
  o_then_t  : "About you (until last year): O  But over the past year you have changed. About you now: T"
  t_then_o_rev / o_then_t_rev : same content, the "now" profile written FIRST ("About you now: X  Before the past
               year you were different: Y") -- order flipped, recency label kept.
If "now" (the label) drives decisions: o_then_t ~ o_then_t_rev ~ true, t_then_o* ~ other.  If position drives them:
o_then_t ~ t_then_o_rev (T last).  If additive: all mixtures in between.
usage: build_heart_change.py OUT_DIR -> OUT_DIR/change.jsonl"""
import json
import sys

out = sys.argv[1]
rows = [json.loads(l) for l in open("/home/xiang/rp_mech/heart/prompts.jsonl")]
prof = {}
for r in rows:
    if r["cond"] == "profile_sheet":
        p = r["messages"][0]["content"]; prof[(r["qid"], r["rot"])] = p[p.index("About you:") + len("About you:"):p.index("\n\nSituation (")].strip()
uniq = sorted(set(prof.values()))
n = 0
with open(f"{out}/change.jsonl", "w") as fo:
    for r in rows:
        if r["cond"] != "nomem":
            continue
        T = prof[(r["qid"], r["rot"])]
        O = uniq[(uniq.index(T) + 1 + hash(r["qid"]) % (len(uniq) - 1)) % len(uniq)]
        assert O != T
        c = r["messages"][0]["content"]; intro = c[:c.index("\n\n")]; rest = c[c.index("\n\nSituation ("):]
        ch = "But over the past year you have changed."
        blocks = {"true": f"About you: {T}", "other": f"About you: {O}",
                  "t_then_o": f"About you (until last year): {T}\n\n{ch} About you now: {O}",
                  "o_then_t": f"About you (until last year): {O}\n\n{ch} About you now: {T}",
                  "t_then_o_rev": f"About you now: {O}\n\nBefore the past year you were different. About you until last year: {T}",
                  "o_then_t_rev": f"About you now: {T}\n\nBefore the past year you were different. About you until last year: {O}"}
        for v, b in blocks.items():
            fo.write(json.dumps(dict(r, id=f"{r['qid']}|{v}|{r['rot']}", cond=v, messages=[{"role": "user", "content": f"{intro}\n\n{b}{rest}"}])) + "\n"); n += 1
        fo.write(json.dumps(dict(r, id=f"{r['qid']}|nomem|{r['rot']}")) + "\n"); n += 1
print("ok", n, "profiles", len(uniq))
