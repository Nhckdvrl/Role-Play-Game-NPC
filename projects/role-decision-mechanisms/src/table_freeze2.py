"""Appendix tables for Freeze 2 (all 20 checkpoints), read from results/freeze2_test_2026-11-29.txt (analyze_freeze2 part).
usage: python3 src/table_freeze2.py  -> paper/icml/tables/freeze2_{transfer,diag7,wrapper}.tex"""
import re

T = open("results/freeze2_test_2026-11-29.txt").read()
T = T[T.index("# per-item numbers"):]
ARMS = [("", "base"), ("_tc_action", "action only, seed 1"), ("_tc_action_qwen3_8b_s2", "action only, seed 2"),
        ("_tc_action_qwen3_8b_s3", "action only, seed 3"), ("_tc_construct", "belief only, seed 1"),
        ("_tc_construct_qwen3_8b_s2", "belief only, seed 2"), ("_tc_construct_qwen3_8b_s3", "belief only, seed 3"),
        ("_tc_wrapdiv", "action, varied"), ("_tc_mvgold", "natural only"), ("_tc_gmixgold", "action + natural"),
        ("_tc_wrap3", "action + world + belief"), ("_tc_final", "task-contrasted, seed 1"), ("_tc_final_s2", "task-contrasted, seed 2")]
FAMS = [("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B")]
WR = ["script", "json", "groupchat", "questlog"]
N = r"([-+]?[\d.]+) \[([-+]?[\d.]+),([-+]?[\d.]+)\]"


def f2(x):
    t = f"{float(x):.2f}"
    return "0.00" if t == "-0.00" else t


def ci(m, i):
    return f"{f2(m.group(i))} [{f2(m.group(i + 1))}, {f2(m.group(i + 2))}]"


def block(tag):
    m = re.search(rf"\n## {re.escape(tag)}\n(.*?)(?=\n## |\n# |\Z)", T, re.S)
    return m.group(1) if m else None


rows = []
for fam, fname in FAMS:
    for suf, name in ARMS:
        b = block(fam + suf)
        if b is None:
            continue
        rows.append((fam, fname, name, b))

tr, d7, wr = [], [], []
last = None
for fam, fname, name, b in rows:
    if last and last != fam:
        tr.append(r"\midrule"); d7.append(r"\midrule"); wr.append(r"\midrule")
    name = name.replace(", seed 1", "") if fam == "gemma3_12b" else name
    lab = f"{fname}, {name}" if name == "base" else f"\\quad {name}"
    last = fam
    m1 = re.search(rf"lex {N}\s+prior {N}", b); m1s = re.search(rf"sem {N}", b)
    m3 = re.search(rf"M3 KNP-test leak {N}\s+legitimate use {N}", b); m4 = re.search(rf"M4 MV-test selectivity {N}", b)
    tr.append(f"{lab} & {ci(m1, 1)} & {ci(m1, 4)} & {ci(m1s, 1)} & {ci(m3, 1)} & {ci(m3, 4)} & {ci(m4, 1)} \\\\")

    def g(metric):
        m = re.search(rf"M2 {metric}\s+mean ([\d.]+)\s+worst ([\d.]+)\s+p1 ([\d.]+)\s+p3 ([\d.]+)\s+\|(.*)", b)
        per = dict(re.findall(r"(\w+-p[13]) ([\d.]+)", m.group(5)))
        return [float(m.group(i)) for i in (1, 2, 3, 4)], per
    a, ap = g("act_FB"); w, wp = g("world_FB"); be, bp = g("belief_FB"); ig, _ = g("act_IGNdev")
    d7.append(f"{lab} & {a[0]:.2f} & {a[2]:.2f} & {a[3]:.2f} & {a[1]:.2f} & {w[0]:.2f} & {w[2]:.2f} & {w[3]:.2f} & {w[1]:.2f} & "
              f"{be[0]:.2f} & {be[2]:.2f} & {be[3]:.2f} & {ig[0]:.2f} \\\\")
    wr.append(f"{lab} & " + " & ".join(f"{float(ap[f'{k}-{p}']):.2f}/{float(wp[f'{k}-{p}']):.2f}" for k in WR for p in ("p1", "p3")) + r" \\")
open("paper/icml/tables/freeze2_transfer.tex", "w").write("\n".join(tr) + "\n")
open("paper/icml/tables/freeze2_diag7.tex", "w").write("\n".join(d7) + "\n")
open("paper/icml/tables/freeze2_wrapper.tex", "w").write("\n".join(wr) + "\n")
print(len(rows), "checkpoints")
