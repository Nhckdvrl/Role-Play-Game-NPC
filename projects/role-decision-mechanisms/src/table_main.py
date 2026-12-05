"""Main-text table: results on the held-out formats per training arm (false-belief cases).  Accuracy = mean probability of
the correct option (Freeze 2 outputs, src/analyze_freeze2.py); selection accuracy = action and world question both right
(src/analyze_diag7_joint.py); written = the same with free-form answers (src/score_freeform.py).  Arms with several seeds:
mean over seeds.  -> paper/icml/tables/main_heldout.tex"""
import os
import re
from statistics import mean

R = "results"
F2 = open(f"{R}/freeze2_test_2026-11-29.txt").read(); F2 = F2[F2.index("# per-item numbers"):]
J = open(f"{R}/diag7_joint_tb_2026-12-05.txt").read()
FF = open(f"{R}/freeform_2026-12-05.txt").read() if os.path.exists(f"{R}/freeform_2026-12-05.txt") else ""
ARMS = [("base", ["qwen3_8b"], ["gemma3_12b"]),
        ("action only", ["qwen3_8b_tc_action", "qwen3_8b_tc_action_qwen3_8b_s2", "qwen3_8b_tc_action_qwen3_8b_s3"], ["gemma3_12b_tc_action"]),
        ("action, varied formats", ["qwen3_8b_tc_wrapdiv"], ["gemma3_12b_tc_wrapdiv"]),
        ("action + natural", ["qwen3_8b_tc_gmixgold"], ["gemma3_12b_tc_gmixgold"]),
        ("belief only", ["qwen3_8b_tc_construct", "qwen3_8b_tc_construct_qwen3_8b_s2", "qwen3_8b_tc_construct_qwen3_8b_s3"], ["gemma3_12b_tc_construct"]),
        ("task-contrasted", ["qwen3_8b_tc_final", "qwen3_8b_tc_final_s2"], ["gemma3_12b_tc_final"])]


def m2(tag, metric):
    b = re.search(rf"\n## {re.escape(tag)}\n(.*?)(?=\n## |\n# |\Z)", F2, re.S).group(1)
    return float(re.search(rf"M2 {metric}\s+mean ([\d.]+)", b).group(1))


def blk(src, tag):
    m = re.search(rf"## {re.escape(tag)}\n(.*?)(?=\n## |\Z)", src, re.S); return m.group(1) if m else None


def sel(tag):
    return float(re.search(r"FB joint act\+world all\s+([\d.]+)", blk(J, tag)).group(1))


def written(tag):
    b = blk(FF, tag.replace("_qwen3_8b_s", "_s")) if FF else None
    return float(re.search(r"selection accuracy \(act and both world\) all\s+([\d.]+)", b).group(1)) if b else None


rows = []
for lab, qt, gt in ARMS:
    cells = []
    for tags in (qt, gt):
        act = mean(m2(t, "act_FB") for t in tags); world = mean((m2(t, "world0_FB") + m2(t, "world1_FB")) / 2 for t in tags)
        bel = mean(m2(t, "belief_FB") for t in tags); s = mean(sel(t) for t in tags)
        w = [written(t) for t in tags]; w = [x for x in w if x is not None]
        cells += [f"{act:.2f}", f"{world:.2f}", f"{bel:.2f}", f"{s:.2f}", f"{mean(w):.2f}" if w else "--"]
    if lab == "task-contrasted":
        cells = [f"\\textbf{{{c}}}" for c in cells]; lab = f"\\textbf{{{lab}}}"
    rows.append(f"{lab} & " + " & ".join(cells[:5]) + " && " + " & ".join(cells[5:]) + r" \\")
    if lab == "base":
        rows.append(r"\addlinespace[2pt]")
open("paper/icml/tables/main_heldout_fmt.tex", "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
