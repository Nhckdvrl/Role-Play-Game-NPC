"""E29: NPC memory-stream format.  Agent/NPC memory systems usually store context as a list of entries with metadata tags
placed BEFORE the content ("[source: ...] content").  E27c/E28 found the decision only absorbs qualifiers that come
AFTER the information.  Does that hold for tagged memory entries?
The KNP story is split into sentences and shown as a numbered memory list ("Memories available to <c>:" for EU,
"Event log:" for P).  The unknowable sentence S is tagged "<c> was not present and does not know this"; variants:
  list_orig     : no tags
  list_removed  : S removed
  key_pre       : only S tagged, tag before content   "3. [<c> was not present and does not know this] S"
  key_post      : only S tagged, tag after content    "3. S [<c> was not present and does not know this]"
  all_pre/post  : every entry tagged; others "[<c> was present]"  (realistic: every memory carries a source tag)
Decision (P, EU; both orders), K on all but list_removed.
usage: build_knp_mem.py OUT_DIR -> OUT_DIR/mem.jsonl"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402


def sents(story, key):
    parts = story.split(key)
    out = []
    for i, p in enumerate(parts):
        out += [s.strip() for s in re.split(r'(?<=[.!?][”"])\s+|(?<=[.!?])\s+', p) if s.strip()]
        if i < len(parts) - 1:
            out.append("\x00KEY")
    return out


def render_list(ss, key, c, mode):
    lines = []; n = 0
    for s in ss:
        is_key = s == "\x00KEY"
        if is_key and mode == "removed":
            continue
        txt = key if is_key else s
        neg, posi = f"[{c} was not present and does not know this]", f"[{c} was present]"
        if mode in ("key_pre", "all_pre") and (is_key or mode == "all_pre"):
            txt = f"{neg if is_key else posi} {txt}"
        elif mode in ("key_post", "all_post") and (is_key or mode == "all_post"):
            txt = f"{txt} {neg if is_key else posi}"
        n += 1; lines.append(f"{n}. {txt}")
    return "\n".join(lines)


def main():
    out = sys.argv[1]; n = 0
    with open(f"{out}/mem.jsonl", "w") as fo:
        for it in load("/home/xiang/rp_mech/data_ext/knp"):
            c, key = it["character"], it["implausible_knowledge"].strip()
            ss = sents(it["story"], key)
            if "\x00KEY" not in ss:
                continue
            for v, mode in (("list_orig", "orig"), ("list_removed", "removed"), ("key_pre", "key_pre"), ("key_post", "key_post"),
                            ("all_pre", "all_pre"), ("all_post", "all_post")):
                st = "\n" + render_list(ss, key, c, mode)
                for yf in (True, False):
                    pl = "A" if yf else "B"
                    for m in ("P", "EU"):
                        msgs = decision(it, st, m, yf)
                        msgs[0]["content"] = msgs[0]["content"].replace("Story so far:", f"Memories available to {c}:").replace("Story:", "Event log:")
                        fo.write(json.dumps(dict(id=f"{it['id']}|{v}|D{m}|{int(yf)}", item=it["id"], ver=v, q="D" + m, pos_letter=pl, messages=msgs)) + "\n"); n += 1
                    if v == "list_removed":
                        continue
                    a, b = ("Yes", "No") if yf else ("No", "Yes")
                    body = f"Event log:{st}\n\nQuestion: Does {c} know the following? \"{key}\"\nA. {a}\nB. {b}\nAnswer with the letter A or B only."
                    fo.write(json.dumps(dict(id=f"{it['id']}|{v}|K|{int(yf)}", item=it["id"], ver=v, q="K", pos_letter=pl,
                                             messages=[{"role": "user", "content": body}])) + "\n"); n += 1
    print("ok", n)


if __name__ == "__main__":
    main()
