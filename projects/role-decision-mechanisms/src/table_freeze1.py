"""Appendix tables for Freeze 1 (all models, all claims), read from results/freeze1_test_2026-11-29.txt.
usage: python3 src/table_freeze1.py  -> paper/icml/tables/freeze1_{c1,c234,c5}.tex"""
import re

T = open("results/freeze1_test_2026-11-29.txt").read()
NAMES = {"qwen3_8b": "Qwen3-8B", "gemma3_12b": "Gemma-3-12B", "llama31_8b": "Llama-3.1-8B", "mistral24b": "Mistral-24B",
         "qwen35_27b": "Qwen3.5-27B", "her32b": "HER-32B"}
CONS = {"lex": "lexical", "prior": "prior belief", "sem": "semantic rule"}
N = r"(-?[\d.]+) \[(-?[\d.]+),(-?[\d.]+)\]"


def f2(x):
    t = f"{float(x):.2f}"
    return "0.00" if t == "-0.00" else t


def ci(m, i):
    return f"{f2(m.group(i))} [{f2(m.group(i + 1))}, {f2(m.group(i + 2))}]"


blocks = {}
for m in re.finditer(r"## Freeze 1, (\S+)\n", T):
    nxt = re.search(r"\n## |\n  C5 ", T[m.end():]); blocks[m.group(1)] = T[m.end():m.end() + (nxt.start() if nxt else len(T))]

out = []
for tag, name in NAMES.items():
    for k, (c, cn) in enumerate(CONS.items()):
        m = re.search(rf"C1 {c}\s*: unseen {N}\s+seen {N}\s+unseen/seen {N}\s+unseen - view {N}", blocks[tag])
        out.append(f"{name if k == 0 else ''} & {cn} & {ci(m, 1)} & {ci(m, 4)} & {ci(m, 7)} & {ci(m, 10)} \\\\")
    out.append(r"\addlinespace")
open("paper/icml/tables/freeze1_c1.tex", "w").write("\n".join(out[:-1]) + "\n")

out = []
for tag, name in NAMES.items():
    b = blocks[tag]
    m2 = re.search(rf"C2 prior search: TV neg {N}\s+pos {N}\s+neg - pos {N}", b)
    s = re.search(rf"C3 search: prior-belief share none {N}\s+bystander-different {N}\s+drop {N}", b)
    t = re.search(rf"C3 tell  : prior-belief share none {N}\s+bystander-different {N}\s+drop {N}", b)
    out.append(f"{name} & {ci(m2, 1)} & {ci(m2, 4)} & {ci(m2, 7)} & {ci(s, 7)} & {ci(t, 7)} \\\\")
open("paper/icml/tables/freeze1_c23.tex", "w").write("\n".join(out) + "\n")

out = []
for tag in ("qwen3_8b", "gemma3_12b"):
    b = blocks[tag]
    l = re.search(rf"C4 lex  : TV full {N}\s+view {N}\s+mask {N}", b)
    p = re.search(rf"C4 prior: TV full {N}\s+view {N}\s+mask {N} \| prior share full {N}\s+view {N}\s+mask {N}", b)
    out.append(f"{NAMES[tag]} & {ci(l, 1)} & {ci(l, 4)} & {ci(l, 7)} & {ci(p, 1)} & {ci(p, 4)} & {ci(p, 7)} \\\\")
    out.append(f" & & & & {ci(p, 10)} & {ci(p, 13)} & {ci(p, 16)} \\\\")
open("paper/icml/tables/freeze1_c4.tex", "w").write("\n".join(out) + "\n")

out = []
for m in re.finditer(rf"C5 MV (P|EU)\s+\((\S+), 80 stories\): selectivity {N}\s+clean-view reference {N}\s+fraction {N}", T):
    form = "third person" if m.group(1) == "P" else "embodied"
    out.append(f"{NAMES[m.group(2)]} & {form} & {ci(m, 3)} & {ci(m, 6)} & {ci(m, 9)} \\\\")
open("paper/icml/tables/freeze1_c5.tex", "w").write("\n".join(out) + "\n")
print("wrote freeze1_c1 / c23 / c4 / c5")
