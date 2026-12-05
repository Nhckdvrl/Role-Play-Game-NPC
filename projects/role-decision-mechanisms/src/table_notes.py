"""Main-text table: what a note appended to prior-belief stories does (Freeze 1 C2 and C3, plus the post-hoc mention-only
control).  -> paper/icml/tables/notes.tex"""
import re

F1 = open("results/freeze1_test_2026-11-29.txt").read(); C = open("results/c3_control_2026-12-05.txt").read()
NAMES = [("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B"), ("llama31_8b", "Llama-3.1-8B"), ("mistral24b", "Mistral-24B"),
         ("qwen35_27b", "Qwen3.5-27B"), ("her32b", "HER-32B")]
f2 = lambda x: "0.00" if f"{float(x):.2f}" == "-0.00" else f"{float(x):.2f}"
rows = []
for tag, name in NAMES:
    b = re.search(rf"## Freeze 1, {tag}\n(.*?)(?=\n## |\n  C5 |\Z)", F1, re.S).group(1)
    c2 = re.search(r"C2 prior search: TV neg ([\d.]+) \S+\s+pos ([\d.]+)", b)
    s3 = re.search(r"C3 search: .*?drop ([-\d.]+)", b); t3 = re.search(r"C3 tell  : .*?drop ([-\d.]+)", b)
    m = re.search(rf"## {tag}\n.*?search: .*?drop mention note ([-\d.]+)", C, re.S)
    rows.append(f"{name} & {f2(c2.group(1))} & {f2(c2.group(2))} & {f2(s3.group(1))} & {f2(t3.group(1))} & {f2(m.group(1)) if m else '--'} \\\\")
open("paper/icml/tables/notes.tex", "w").write("\n".join(rows) + "\n"); print("\n".join(rows))
