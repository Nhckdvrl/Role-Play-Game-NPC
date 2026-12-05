"""Appendix table: selection accuracy (action and world both right, false-belief cases) and true-belief accuracy per checkpoint,
read from results/diag7_joint_tb_2026-12-05.txt (src/analyze_diag7_joint.py).  -> paper/icml/tables/freeze2_selection.tex"""
import re

T = open("results/diag7_joint_tb_2026-12-05.txt").read()
ARMS = [("", "base"), ("_tc_action", "action only, seed 1"), ("_tc_action_qwen3_8b_s2", "action only, seed 2"),
        ("_tc_action_qwen3_8b_s3", "action only, seed 3"), ("_tc_construct", "belief only, seed 1"),
        ("_tc_construct_qwen3_8b_s2", "belief only, seed 2"), ("_tc_construct_qwen3_8b_s3", "belief only, seed 3"),
        ("_tc_wrapdiv", "action, varied"), ("_tc_mvgold", "natural only"), ("_tc_gmixgold", "action + natural"),
        ("_tc_wrap3", "action + world + belief"), ("_tc_final", "task-contrasted, seed 1"), ("_tc_final_s2", "task-contrasted, seed 2")]
out = []
for fam, fname in (("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B")):
    if out:
        out.append(r"\midrule")
    for suf, name in ARMS:
        m = re.search(rf"## {re.escape(fam + suf)}\n(.*?)(?=\n## |\Z)", T, re.S)
        if not m:
            continue
        b = m.group(1)
        name = name.replace(", seed 1", "") if fam == "gemma3_12b" else name
        lab = f"{fname}, {name}" if name == "base" else f"\\quad {name}"
        tb = re.search(r"TB accuracy\s+act ([\d.]+)\s+world ([\d.]+)\s+belief ([\d.]+)", b)
        g = lambda k: re.search(rf"FB joint {re.escape(k[0])}\s+{re.escape(k[1])}\s+([\d.]+) \[([\d.]+),([\d.]+)\]", b)
        cells = []
        for k in (("act+world", "all"), ("act+world", "p1"), ("act+world", "p3"), ("act+world", "all-noJSON1p"), ("all3", "all")):
            e = g(k); cells.append(f"{float(e.group(1)):.2f}" + (f" [{float(e.group(2)):.2f}, {float(e.group(3)):.2f}]" if k == ("act+world", "all") else ""))
        out.append(f"{lab} & " + " & ".join(cells) + " & " + " & ".join(f"{float(tb.group(i)):.2f}" for i in (1, 2, 3)) + r" \\")
open("paper/icml/tables/freeze2_selection.tex", "w").write("\n".join(out) + "\n")
print(len(out), "rows")
