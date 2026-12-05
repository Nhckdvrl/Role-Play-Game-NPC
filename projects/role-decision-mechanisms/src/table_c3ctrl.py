"""Appendix table for the post-hoc C3 control (results/c3_control_2026-12-05.txt) -> paper/icml/tables/c3ctrl.tex"""
import re

T = open("results/c3_control_2026-12-05.txt").read()
NAMES = [("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B"), ("llama31_8b", "Llama-3.1-8B"), ("mistral24b", "Mistral-24B"), ("her32b", "HER-32B")]
N = r"([-\d.]+) \[([-\d.]+),([-\d.]+)\]"
f2 = lambda x: "0.00" if f"{float(x):.2f}" == "-0.00" else f"{float(x):.2f}"
rows = []
for tag, name in NAMES:
    m = re.search(rf"## {tag}\n(.*?)(?=\n## |\Z)", T, re.S)
    if not m:
        continue
    cells = []
    for task in ("search", "tell"):
        r = re.search(rf"{task}\s*: share none {N}\s+drop belief note {N}\s+drop mention note {N}", m.group(1))
        cells += [f"{f2(r.group(i))} [{f2(r.group(i + 1))}, {f2(r.group(i + 2))}]" for i in (4, 7)]
    rows.append(f"{name} & " + " & ".join(cells) + r" \\")
open("paper/icml/tables/c3ctrl.tex", "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
