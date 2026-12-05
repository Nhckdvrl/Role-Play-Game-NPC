"""Figure 4: single-task training moves the default perspective; contrasting questions teaches the choice
(Freeze 2 held-out-format outputs; selection accuracy from src/analyze_diag7_joint.py; written answers from score_freeform.py)."""
import os
import re
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

import paperstyle as S

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "../../../results")
F2 = open(os.path.join(RES, "freeze2_test_2026-11-29.txt")).read(); F2 = F2[F2.index("# per-item numbers"):]
J = open(os.path.join(RES, "diag7_joint_tb_2026-12-05.txt")).read()
FFP = os.path.join(RES, "freeform_2026-12-05.txt"); FF = open(FFP).read() if os.path.exists(FFP) else ""
# arm: (label, colour, marker, Qwen tags, Gemma tags)
ARMS = [("base", S.BASE, "o", ["qwen3_8b"], ["gemma3_12b"]),
        ("action only", S.CHAR, "o", ["qwen3_8b_tc_action", "qwen3_8b_tc_action_qwen3_8b_s2", "qwen3_8b_tc_action_qwen3_8b_s3"], ["gemma3_12b_tc_action"]),
        ("action, varied formats", S.CHAR, "s", ["qwen3_8b_tc_wrapdiv"], ["gemma3_12b_tc_wrapdiv"]),
        ("action + natural", S.CHAR, "D", ["qwen3_8b_tc_gmixgold"], ["gemma3_12b_tc_gmixgold"]),
        ("belief only", S.BELIEF, "^", ["qwen3_8b_tc_construct", "qwen3_8b_tc_construct_qwen3_8b_s2", "qwen3_8b_tc_construct_qwen3_8b_s3"], ["gemma3_12b_tc_construct"]),
        ("task-contrasted", S.FINAL, "o", ["qwen3_8b_tc_final", "qwen3_8b_tc_final_s2"], ["gemma3_12b_tc_final"])]


def m2(tag, metric):
    b = re.search(rf"\n## {re.escape(tag)}\n(.*?)(?=\n## |\n# |\Z)", F2, re.S).group(1)
    return float(re.search(rf"M2 {metric}\s+mean ([\d.]+)", b).group(1))


def sel(tag, src=J, key="FB joint act+world all"):
    b = re.search(rf"## {re.escape(tag)}\n(.*?)(?=\n## |\Z)", src, re.S)
    if not b:
        return None
    m = re.search(rf"{re.escape(key)}\s+([\d.]+) \[([\d.]+),([\d.]+)\]", b.group(1))
    return tuple(float(m.group(i)) for i in (1, 2, 3)) if m else None


S.setup()
fig = plt.figure(figsize=(6.75, 1.95))
gs = fig.add_gridspec(1, 4, width_ratios=[1, 1, 0.12, 1.45], wspace=0.28)
OFF = {"base": (0.0, -0.055), "action only": (-0.1, -0.02), "action, varied formats": (-0.13, 0.035), "action + natural": (-0.16, -0.02),
       "belief only": (0.0, -0.05), "task-contrasted": (-0.07, -0.055)}
for k, (fam, title) in enumerate((("q", "(a) Qwen3-8B"), ("g", "(b) Gemma-3-12B"))):
    ax = fig.add_subplot(gs[0, k]); S.grid(ax, "both")
    ax.add_patch(Rectangle((0.8, 0.8), 0.22, 0.22, color=S.FINAL, alpha=0.07, lw=0, zorder=0))
    ax.text(0.815, 1.0, "goal", fontsize=5.8, color=S.FINAL, ha="left", va="top")
    pts = {}
    for lab, col, mk, qt, gt in ARMS:
        tags = qt if fam == "q" else gt
        a = mean(m2(t, "act_FB") for t in tags); w = mean((m2(t, "world0_FB") + m2(t, "world1_FB")) / 2 for t in tags); pts[lab] = (a, w)
    b0 = pts["base"]
    for lab, col, mk, qt, gt in ARMS:
        a, w = pts[lab]
        if lab != "base":
            ax.annotate("", xy=(a, w), xytext=b0, arrowprops=dict(arrowstyle="-|>", color=col, lw=0.6, alpha=0.55, mutation_scale=5,
                                                                shrinkA=3, shrinkB=3), zorder=2)
        ax.scatter([a], [w], marker=mk, s=22 if lab != "task-contrasted" else 30, color=col, edgecolor=S.edge(col), lw=0.5, zorder=4)
        dx, dy = OFF[lab]
        if fam == "q" or lab in ("base", "task-contrasted"):
            ax.text(a + dx, w + dy, lab, fontsize=5.6, color=S.INK2, ha="center", va="center")
    ax.set_xlim(0.35, 1.02); ax.set_ylim(0.35, 1.02); ax.set_xticks([0.4, 0.6, 0.8, 1.0]); ax.set_yticks([0.4, 0.6, 0.8, 1.0])
    ax.set_xticklabels([".4", ".6", ".8", "1"]); ax.set_yticklabels([".4", ".6", ".8", "1"] if k == 0 else [])
    ax.set_xlabel("action accuracy"); ax.set_title(title)
    if k == 0:
        ax.set_ylabel("world-question accuracy")
# ---- (c) selection accuracy
ax = fig.add_subplot(gs[0, 3]); S.grid(ax)
labels = [a[0] for a in ARMS]
for i, (lab, col, mk, qt, gt) in enumerate(ARMS):
    y = len(ARMS) - 1 - i
    for fam, tags, dy, fmk in (("q", qt, 0.16, "o"), ("g", gt, -0.16, "s")):
        vals = [sel(t) for t in tags]
        est = mean(v[0] for v in vals)
        if len(vals) > 1:
            ax.scatter([v[0] for v in vals], [y + dy] * len(vals), s=5, color=col, alpha=0.45, lw=0, zorder=3)
        else:
            ax.plot([vals[0][1], vals[0][2]], [y + dy, y + dy], color=S.line(col), lw=0.7, zorder=2)
        ax.scatter([est], [y + dy], marker=fmk, s=17, color=col, edgecolor=S.edge(col), lw=0.4, zorder=4)
        ffv = [sel(t.replace("_qwen3_8b_s", "_s"), FF, "selection accuracy (act and both world) all") for t in tags] if FF else []
        ffv = [v for v in ffv if v]
        if ffv:
            ax.scatter([mean(v[0] for v in ffv)], [y + dy], marker=fmk, s=17, facecolor="white", edgecolor=S.line(col), lw=0.7, zorder=5)
base_q = sel("qwen3_8b")[0]
ax.set_yticks(range(len(ARMS))); ax.set_yticklabels(labels[::-1]); ax.tick_params(axis="y", length=0)
ax.set_xlim(0, 1); ax.set_xticks([0, 0.25, 0.5, 0.75, 1]); ax.set_xticklabels(["0", ".25", ".5", ".75", "1"])
ax.set_xlabel("selection accuracy (action and world question both right)"); ax.set_title("(c) Only task contrast teaches the choice")
h = [Line2D([], [], marker="o", ls="", color=S.INK2, ms=3.2, label="Qwen3-8B"), Line2D([], [], marker="s", ls="", color=S.INK2, ms=3.2, label="Gemma-3-12B")]
if FF:
    h.append(Line2D([], [], marker="o", ls="", mfc="white", mec=S.INK2, ms=3.2, label="written answers"))
ax.legend(handles=h, loc="lower left", fontsize=5.8, handletextpad=0.1, borderaxespad=0.1)
fig.savefig(os.path.join(HERE, "fig_partB.pdf")); print("wrote fig_partB.pdf", "with free-form" if FF else "")
