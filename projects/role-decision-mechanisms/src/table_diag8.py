"""LaTeX rows for the appendix table of the JSON-residual factorial (world accuracy per cell), read from the results file.
usage: python3 src/table_diag8.py [results/diag8_json_residual_2026-11-29.txt]"""
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "results/diag8_json_residual_2026-11-29.txt"
txt = open(path).read()
ROWS = [("qwen3_8b", "Qwen3-8B base"), ("qwen3_8b_tc_action", r"\quad action only"), ("qwen3_8b_tc_construct", r"\quad belief only"),
        ("qwen3_8b_tc_gmixgold", r"\quad action + natural"), ("qwen3_8b_tc_final", r"\quad task-contrasted, seed 1"),
        ("qwen3_8b_tc_final_s2", r"\quad task-contrasted, seed 2"), ("gemma3_12b", "Gemma-3-12B base"),
        ("gemma3_12b_tc_construct", r"\quad belief only"), ("gemma3_12b_tc_gmixgold", r"\quad action + natural"),
        ("gemma3_12b_tc_final", r"\quad task-contrasted")]
CELLS = ["json-you-pre", "json-you-post", "json-focal-pre", "json-focal-post", "text-you-pre", "text-you-post", "text-focal-pre",
         "text-focal-post", "json-none--", "text-none--"]
for tag, name in ROWS:
    blk = re.search(rf"## {tag}\n(.*?)(?=\n## |\Z)", txt, re.S).group(1)
    vals = [float(re.search(rf"^\s+{re.escape(c)}\s+([\d.]+)", blk, re.M).group(1)) for c in CELLS]
    print(name + " & " + " & ".join(f"{v:.2f}" for v in vals) + r" \\")
