"""Appendix table: written answers on the held-out formats, per checkpoint: correct / wrong / third-place-or-neither rates for the
action and the world question (first phrasing), and selection accuracy with a trajectory interval.
Reads results/freeform_2026-12-05.txt.  -> paper/icml/tables/freeform.tex"""
import re

T = open("results/freeform_2026-12-05.txt").read()
ORDER = [("qwen3_8b", "Qwen3-8B, base"), ("qwen3_8b_think", "\\quad base, thinking"), ("qwen3_8b_tc_action", "\\quad action only, seed 1"),
         ("qwen3_8b_tc_action_s2", "\\quad action only, seed 2"), ("qwen3_8b_tc_action_s3", "\\quad action only, seed 3"),
         ("qwen3_8b_tc_wrapdiv", "\\quad action, varied"), ("qwen3_8b_tc_gmixgold", "\\quad action + natural"),
         ("qwen3_8b_tc_construct", "\\quad belief only, seed 1"), ("qwen3_8b_tc_final", "\\quad task-contrasted, seed 1"),
         ("qwen3_8b_tc_final_s2", "\\quad task-contrasted, seed 2"), ("gemma3_12b", "Gemma-3-12B, base"), ("gemma3_12b_tc_action", "\\quad action only"),
         ("gemma3_12b_tc_wrapdiv", "\\quad action, varied"), ("gemma3_12b_tc_gmixgold", "\\quad action + natural"),
         ("gemma3_12b_tc_construct", "\\quad belief only"), ("gemma3_12b_tc_final", "\\quad task-contrasted")]
rows = []
for tag, lab in ORDER:
    m = re.search(rf"## {re.escape(tag)}\n(.*?)(?=\n## |\Z)", T, re.S)
    if not m:
        continue
    b = m.group(1)
    if tag == "gemma3_12b" and rows:
        rows.append(r"\midrule")

    def rate(q, kind):
        cs = re.findall(rf"{q}\s+p[13]: correct ([\d.]+)\s+wrong ([\d.]+)\s+both ([\d.]+)\s+neither ([\d.]+)", b)
        k = {"correct": 0, "wrong": 1, "other": 3}[kind]
        v = [float(c[k]) + (float(c[2]) if kind == "other" else 0) for c in cs]
        return sum(v) / len(v)
    s = re.search(r"selection accuracy \(act and both world\) all\s+([\d.]+) \[([\d.]+),([\d.]+)\]", b)
    rows.append(f"{lab} & " + " & ".join(f"{rate(q, k):.2f}" for q in ("act", "world0") for k in ("correct", "wrong", "other"))
                + f" & {float(s.group(1)):.2f} [{float(s.group(2)):.2f}, {float(s.group(3)):.2f}] \\\\")
open("paper/icml/tables/freeform.tex", "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
