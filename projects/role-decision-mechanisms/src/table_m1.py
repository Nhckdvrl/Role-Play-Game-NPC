"""Main-text table: selectivity on the controlled stories after training (Freeze 2, M1): dependence on the seen event minus
dependence on the unseen event.  Qwen3-8B arms: mean over three seeds with the range.  -> paper/icml/tables/m1.tex"""
import re
from statistics import mean

F2 = open("results/freeze2_test_2026-11-29.txt").read(); F2 = F2[F2.index("# per-item numbers"):]


def sel(tag, c):
    b = re.search(rf"\n## {re.escape(tag)}\n(.*?)(?=\n## |\n# |\Z)", F2, re.S).group(1)
    return float(re.search(rf"{c} ([-+\d.]+) \[", b).group(1))


f2 = lambda x: "0.00" if f"{x:.2f}" == "-0.00" else f"{x:.2f}"
ROWS = [("Qwen3-8B", [("base", ["qwen3_8b"]), ("trained on beliefs", ["qwen3_8b_tc_construct", "qwen3_8b_tc_construct_qwen3_8b_s2", "qwen3_8b_tc_construct_qwen3_8b_s3"]),
                      ("trained on actions", ["qwen3_8b_tc_action", "qwen3_8b_tc_action_qwen3_8b_s2", "qwen3_8b_tc_action_qwen3_8b_s3"])]),
        ("Gemma-3-12B", [("base", ["gemma3_12b"]), ("trained on beliefs", ["gemma3_12b_tc_construct"]), ("trained on actions", ["gemma3_12b_tc_action"])])]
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
