"""Collect free-form results (score_freeform.py) for every finished run into results/freeform_2026-12-05.txt, one '## TAG'
block per checkpoint.  usage: report_freeform.py [OUT]"""
import glob
import os
import subprocess
import sys

H = os.path.expanduser; D = H("~/rp_mech/freeform"); NP = sum(1 for _ in open(f"{D}/prompts.jsonl"))
OUT = sys.argv[1] if len(sys.argv) > 1 else "results/freeform_2026-12-05.txt"
out = ["# Written answers on the held-out formats (post hoc, exploratory; src/build_freeform.py, gen_freeform.py, score_freeform.py).",
       "# False-belief cases, 1,400 (unit x narrative x wrapper x person), greedy decoding; an answer is correct if it names the required place",
       "# and not the other candidate.  Selection accuracy: action and both world questions correct.  Trajectory bootstrap."]
for fn in sorted(glob.glob(f"{D}/runs/ff_*.jsonl")):
    tag = os.path.basename(fn)[3:-6]
    if sum(1 for _ in open(fn)) != NP:   # unfinished run
        continue
    res = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "score_freeform.py"), fn], capture_output=True, text=True).stdout
    out.append(f"## {tag}"); out += [l for l in res.splitlines() if not l.startswith("## ")]
open(OUT, "w").write("\n".join(out) + "\n")
print("\n".join(l for l in out if l.startswith("## ") or "selection accuracy (act and both world) all" in l))
