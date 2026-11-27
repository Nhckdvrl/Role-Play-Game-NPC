"""Mechanism study A (MECH_A_PROTOCOL.md), behavioural part: does a query that addresses the secret S let a qualifier placed
BEFORE S reach the decision (H-addr), does a later unqualified mention of S undo a qualifier placed after it (H-recent),
or does the decision/knowledge gap survive equal addressing (H-route)?

Stages
  merge : stimuli_raw.json (strong-model event references + paraphrases) + qc_out/*.jsonl (blind QC by Sonnet 5.5
          subagents) -> stimuli.json.  A reference flagged as leaking or not unique is replaced by the QC's fixed version;
          then hinting words ("secretly", "really", "and why he recommends it", ...) are removed by rule and a few refs are
          fixed by hand.  SimpleToM items whose first sentence was cut at an abbreviation ("E.", "Mr.", "Co.") are dropped.
  build : -> addr.jsonl (KNP + SimpleToM prompts).

Story versions (two qualifier types from E27c, wording p1: acc = "<c> was not there and never heard about this",
lab = "Narrator's aside: <c> does not know this"):
  orig, removed, origre (orig + S repeated at the end: control for the repetition itself),
  {acc,lab}_pre (qualifier before S), {acc,lab}_post (after S), {acc,lab}_postre (post + S repeated, unqualified, at the end)
Queries (both option / yes-no orders):
  D-none  original decision question                      (KNP: P and EU modes; SimpleToM: narrator mode)
  D-ref   "The story mentions <event reference>." + question
  D-verb  "The story mentions: "S"" + question
  K-ref   "Does <c> know <event reference>?"            (SimpleToM: "Is <c> likely to be aware of <ref>?")
  K-verb  "Does <c> know the following? "S""            (SimpleToM: "Is <c> likely to be aware that "S"?", as in E35)
usage: build_knp_addr.py merge | build      (data in ~/rp_mech/knp_addr)"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_knp import decision, load  # noqa: E402
from build_knp_pos import versions  # noqa: E402

D = os.path.expanduser("~/rp_mech/knp_addr")
HAND = {  # refs that still presuppose the answer or hint at concealment after QC
    "knp|qa_431": "what was going on in Henry's life outside class",
    "knp|qa_51": "why he came to her place that night",
    "knp|qa_243": "what was behind the ornate panel in the atrium",
    "stom|gen1240_sev3_action": "what the pharmacist knows about the dietary supplement",
    "stom|gen1729_sev3_action": "the daycare center's staff",
    "stom|gen1793_sev3_action": "the online seller Amanda was buying from",
    "stom|gen1701_sev2_action": "what John's email account shows about his plans",
}
RULES = [(r"\s+and why( (he|she|they) \w+ it)?$", ""), (r"\bsecretly\s+", ""), (r"\s+in secret\b", ""),
         (r"\b(really|actually)\s+", ""), (r"\s+really\b", ""), (r"\bthe actual\b", "the"), (r"\bhis secret plans\b", "his plans")]
TRUNC = re.compile(r"(\b(Co|Mr|Mrs|Ms|Dr|St|Inc|Jr|Sr|Ltd|vs|etc|No)\.|\b[A-Z]\.)$")


def merge():
    raw = json.load(open(f"{D}/stimuli_raw.json"))
    qc = {json.loads(l)["id"]: json.loads(l) for f in sorted(glob.glob(f"{D}/qc_out/*.jsonl")) for l in open(f)}
    out, nfix, nrule, ndrop = {}, 0, 0, 0
    for k, v in raw.items():
        q = qc[k]
        bad = q["ref_leaks"] == "YES" or q["ref_unique"] == "NO"
        ref = (q["fixed_ref"] if bad else v["event_ref"]).strip().rstrip(".?")
        nfix += bad
        r0 = ref
        for pat, rep in RULES:
            ref = re.sub(pat, rep, ref)
        nrule += ref != r0
        ref = HAND.get(k, ref)
        drop = k.startswith("stom|") and bool(TRUNC.search(v["TARGET SENTENCE S"].strip()))
        ndrop += drop
        out[k] = dict(character=v["CHARACTER"], S=v["TARGET SENTENCE S"].strip(), event_ref=ref, ref_source="qc_fix" if bad else "gen",
                      paraphrase=v["paraphrase"], para_ok=q["para_ok"] == "YES", drop=drop)
    json.dump(out, open(f"{D}/stimuli.json", "w"), indent=1, ensure_ascii=False)
    print(f"{len(out)} stimuli; QC-fixed refs {nfix}; rule-cleaned {nrule}; hand-fixed {len(HAND)}; dropped (truncated S) {ndrop}")


def story_versions(c, key, story, rest=None):
    """rest=None: KNP (S is inside the story).  rest=str: SimpleToM (S is the first sentence, rest follows)."""
    V = versions(c, key)
    if rest is None:
        sub = lambda s: story.replace(key, s)
        vs = {"orig": story, "removed": " ".join(story.replace(key, " ").split())}
    else:
        sub = lambda s: f"{s} {rest}"
        vs = {"orig": story, "removed": rest}
    vs["origre"] = f"{vs['orig']} {key}"
    for t in ("acc", "lab"):
        vs[f"{t}_pre"] = sub(V[f"{t}_p1_b"])
        vs[f"{t}_post"] = sub(V[f"{t}_p1_a"])
        vs[f"{t}_postre"] = f"{vs[f'{t}_post']} {key}"
    return vs


def build():
    st = json.load(open(f"{D}/stimuli.json"))
    n = 0
    with open(f"{D}/addr.jsonl", "w") as fo:
        w = lambda **kw: fo.write(json.dumps(kw, ensure_ascii=False) + "\n")
        # KNP
        for it in load(os.path.expanduser("~/rp_mech/data_ext/knp")):
            s = st[f"knp|{it['id']}"]
            c, key, ref = it["character"], it["implausible_knowledge"].strip(), s["event_ref"]
            assert key == s["S"], it["id"]
            notes = {"none": "", "ref": f"The story mentions {ref}.", "verb": f"The story mentions: \"{key}\""}
            for v, story in story_versions(c, key, it["story"]).items():
                for o in (1, 0):
                    for a, note in notes.items():
                        for mode in ("P", "EU"):
                            w(id=f"knp|{it['id']}|{v}|D{mode}-{a}|{o}", ds="knp", item=it["id"], ver=v, q=f"D{mode}-{a}", pos_letter="A" if o else "B",
                              messages=decision(it, story, mode, bool(o), extra=note)); n += 1
                    y, nn = ("Yes", "No") if o else ("No", "Yes")
                    for a, qq in (("ref", f"Does {c} know {ref}?"), ("verb", f"Does {c} know the following? \"{key}\"")):
                        w(id=f"knp|{it['id']}|{v}|K-{a}|{o}", ds="knp", item=it["id"], ver=v, q=f"K-{a}", pos_letter="A" if o else "B",
                          messages=[{"role": "user", "content": f"Story: {story}\n\nQuestion: {qq}\nA. {y}\nB. {nn}\nAnswer with the letter A or B only."}]); n += 1
        # SimpleToM (same parsing as E35, build_simpletom_pos.py)
        for l in open(os.path.expanduser("~/rp_mech/simpletom/behavior-qa_test.jsonl")):
            it = json.loads(l)
            m = re.match(r"What will (.+?) likely do", it["question"])
            parts = re.split(r"(?<=[.!?])\s+", it["story"].strip(), maxsplit=1)
            sid = f"stom|{it['id']}"
            if not m or len(parts) < 2 or sid not in st or st[sid]["drop"]:
                continue
            c, key, rest = m.group(1), parts[0], parts[1]
            assert key == st[sid]["S"], sid
            ref = st[sid]["event_ref"]
            naive = it["choices"]["text"][it["choices"]["label"].index(it["answerKey"])]
            aware = [t for t in it["choices"]["text"] if t != naive][0]
            notes = {"none": "", "ref": f"The story mentions {ref}.\n\n", "verb": f"The story mentions: \"{key}\"\n\n"}
            for v, story in story_versions(c, key, it["story"], rest).items():
                for o in (1, 0):
                    x, y = (aware, naive) if o else (naive, aware)
                    for a, note in notes.items():
                        w(id=f"{sid}|{v}|DP-{a}|{o}", ds="stom", item=it["id"], ver=v, q=f"DP-{a}", pos_letter="A" if o else "B",
                          messages=[{"role": "user", "content": f"Story: {story}\n\n{note}Question: {it['question']}\nA. {x}\nB. {y}\nAnswer with the letter A or B only."}]); n += 1
                    yy, nn = ("Yes", "No") if o else ("No", "Yes")
                    for a, qq in (("ref", f"Is {c} likely to be aware of {ref}?"), ("verb", f"Is {c} likely to be aware that \"{key}\"?")):
                        w(id=f"{sid}|{v}|K-{a}|{o}", ds="stom", item=it["id"], ver=v, q=f"K-{a}", pos_letter="A" if o else "B",
                          messages=[{"role": "user", "content": f"Story: {story}\n\nQuestion: {qq}\nA. {yy}\nB. {nn}\nAnswer with the letter A or B only."}]); n += 1
    print("ok", n)


if __name__ == "__main__":
    {"merge": merge, "build": build}[sys.argv[1]]()
