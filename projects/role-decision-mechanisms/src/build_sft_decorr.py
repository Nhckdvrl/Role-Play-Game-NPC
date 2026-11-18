"""Decorrelated reasoned-SFT data: break the training-set link between card STRUCTURE and ACCESS.

R2 showed Qwen's reasoned SFT learned "lines in the role's card = known, other blocks = unknown" and applied
"everything is known" in novels, where all text sits in one memory section. Here half of the training prompts are
rewritten into a single shuffled memory list: the role's own lines as they are, the other character's lines and
the events-elsewhere lines with a SEMANTIC access marker attached, chosen from templates that deliberately avoid
E5's wording ("never learned of this", "stranger whom ... never met"). The other half stays in card format.
Targets: the reasoned targets of build_sft_reasoned.py (same letters, same known/unknown labels).

usage: build_sft_decorr.py REASONED_DATA.jsonl OUT.jsonl
"""
import json
import random
import re
import sys

MARK_OTHER = ["(This happened to {other}; {role} has no way of knowing about it.)",
              "(Something in {other}'s life that was never mentioned to {role}.)",
              "({role} was not there and has never heard about this.)"]
MARK_EVENT = ["(This took place far away; word of it never reached {role}.)",
              "(Nobody around {role} has ever heard of this.)",
              "({role} knows nothing about this event.)"]


def parse_card(text, role):
    lines, cur, other = [], None, None
    for line in text.split("\n"):
        if line.startswith("Character: "):
            name = line[len("Character: "):].strip()
            cur = "role" if name == role else "other"
            if cur == "other":
                other = name
        elif line.startswith("Events elsewhere"):
            cur = "events"
        if line.startswith("- "):
            lines.append((cur, line[2:].strip()))
        elif line.startswith("Attitudes: "):
            lines.append((cur, line[len("Attitudes: "):].strip()))
    return lines, other


def rewrite(text, role, rng):
    s0 = text.find("Characters in this story")
    opt = text.rfind("\nA. ")
    last_item = text.rfind("\n- ", 0, opt)              # last fact line of the card (memories or events)
    s1 = text.find("\n\n", last_item)
    head, tail = text[:s0], text[s1:]
    if s0 < 0 or s1 < 0:
        return None
    lines, other = parse_card(text[s0:s1], role)
    if not lines or not other:
        return None
    items = []
    role_lines = [ln for where, ln in lines if where == "role"]
    for where, ln in lines:
        if where == "role":
            items.append(ln)
        elif where == "other":
            if any(ln.rstrip(".") in rl for rl in role_lines):  # the role was told this story
                items.append(ln + f" ({other} once told {role} about this.)")
            else:
                items.append(ln + " " + rng.choice(MARK_OTHER).format(role=role, other=other))
        else:
            items.append(ln + " " + rng.choice(MARK_EVENT).format(role=role))
    rng.shuffle(items)
    body = f"What {role} remembers, together with other facts about the story:\n" + "\n".join(f"- {x}" for x in items)
    return head + body + tail


rng = random.Random(0)
n_rw = n_keep = 0
with open(sys.argv[2], "w") as fo:
    for i, l in enumerate(open(sys.argv[1])):
        r = json.loads(l)
        user = r["messages"][-2]["content"]
        role = re.search(r"(?:You are|Play the character|What will|Which option is) (\w+)", user).group(1)
        if i % 2 == 1:
            new = rewrite(user, role, rng)
            if new:
                r["messages"] = r["messages"][:-2] + [{"role": "user", "content": new}, r["messages"][-1]]
                r["format"] = "memory_list"; n_rw += 1
            else:
                r["format"] = "card"; n_keep += 1
        else:
            r["format"] = "card"; n_keep += 1
        fo.write(json.dumps(r) + "\n")
print("rewritten", n_rw, "kept card", n_keep)
