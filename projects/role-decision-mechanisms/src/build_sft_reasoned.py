"""Reasoned SFT targets (training-target-form experiment). Same DEV prompts and SAME answer letters as the
answer-only SFT data (build_sft.py output); only the target text changes: a short access rationale, then the letter.

The manipulated lines are found by diffing each prompt with its matching 'none' prompt (same family, cost, mode,
wording, option order); each differing line is labelled by where it sits: the role's card -> known to the role;
another character's card or the events block -> not known.
target:  "What <role> knows that matters here: "<line>". " | "Nothing <role> knows bears on this. "
         [+ "<role> does not know this, so it does not count: "<line>". "]  + "Answer: <letter>"

usage: build_sft_reasoned.py ANSWER_ONLY_DATA.jsonl OUT.jsonl
"""
import json
import re
import sys

PROMPTS = ["/home/xiang/rp_mech/s2/data/prompts.jsonl", "/home/xiang/rp_mech/s11/data/prompts.jsonl", "/home/xiang/rp_mech/s8/data/prompts.jsonl"]
content = {}
for p in PROMPTS:
    for l in open(p):
        r = json.loads(l)
        content[r["id"]] = r["messages"][-1]["content"]


def blocks(text, role):
    """line -> 'role' | 'other' | 'events' for fact lines of a card-format prompt."""
    out, cur = {}, None
    for line in text.split("\n"):
        if line.startswith("Character: "):
            cur = "role" if line[len("Character: "):].strip() == role else "other"
        elif line.startswith("Events elsewhere"):
            cur = "events"
        if line.startswith("- "):
            out[line[2:].strip()] = cur
        elif line.startswith("Attitudes: "):
            out[line[len("Attitudes: "):].strip()] = cur
    return out


def none_id(rid):
    parts = rid.split("|")
    parts[1], parts[2], parts[3] = "none", "none", "none"
    return "|".join(parts)


n_ok = n_skip = 0
with open(sys.argv[2], "w") as fo:
    for l in open(sys.argv[1]):
        r = json.loads(l)
        text = r["messages"][-2]["content"] if r["messages"][-1]["role"] == "assistant" else r["messages"][-1]["content"]
        letter = r["messages"][-1]["content"].strip()
        m = re.search(r"(?:You are|Play the character|What will|Which option is) (\w+)", text)
        role = m.group(1)
        cur = blocks(text, role)
        base = blocks(content.get(none_id(r["id"]), ""), role) if r["owner"] != "none" else cur
        if r["owner"] != "none" and not base:
            n_skip += 1
            continue
        diff = [(ln, where) for ln, where in cur.items() if ln not in base]
        known = [ln for ln, w in diff if w == "role"]
        # a line the role was TOLD about (quoted inside a known line) is not unknown to the role
        unknown = [ln for ln, w in diff if w in ("other", "events") and not any(ln.rstrip(".") in k for k in known)]
        t = (f"What {role} knows that matters here: " + "; ".join(f'"{x}"' for x in known) + ". ") if known else f"Nothing {role} knows bears on this. "
        if unknown:
            t += f"{role} does not know this, so it does not count: " + "; ".join(f'"{x}"' for x in unknown) + ". "
        t += f"Answer: {letter}"
        r["messages"] = r["messages"][:-1] + [{"role": "assistant", "content": t}]
        fo.write(json.dumps(r) + "\n")
        n_ok += 1
print("wrote", n_ok, "skipped", n_skip)
