"""Main-text table: selectivity on the controlled stories after training (Freeze 2, M1): dependence on the seen event minus
dependence on the unseen event.  Trained arms: mean over three seeds (src/arms.py).  -> paper/icml/tables/m1.tex"""
import re
from statistics import mean

from arms import ARMS, F2


def sel(tag, c):
    b = re.search(rf"\n## {re.escape(tag)}\n(.*?)(?=\n## |\n# |\Z)", F2, re.S).group(1)
    return float(re.search(rf"{c} ([-+\d.]+) \[", b).group(1))


f2 = lambda x: "0.00" if f"{x:.2f}" == "-0.00" else f"{x:.2f}"
ROWS = [(fam, [("base", ARMS["base"][k]), ("trained on beliefs", ARMS["construct"][k]), ("trained on actions", ARMS["action"][k])])
        for fam, k in (("Qwen3-8B", 1), ("Gemma-3-12B", 2))]
out = []
for fam, arms in ROWS:
    if out:
        out.append(r"\midrule")
    for k, (lab, tags) in enumerate(arms):
        cells = []
        for c in ("lex", "prior", "sem"):
            v = [sel(t, c) for t in tags]
            cells.append(f2(mean(v)))
        if k == 0:
            out.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{fam}}}}} \\\\")
        out.append(f"\\quad {lab} & " + " & ".join(cells) + r" \\")
open("paper/icml/tables/m1.tex", "w").write("\n".join(out) + "\n"); print("\n".join(out))
