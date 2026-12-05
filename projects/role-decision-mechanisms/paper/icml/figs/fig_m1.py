"""Single-column figure: on the controlled stories (never seen in training), action supervision makes decisions selective, belief
supervision barely does (Freeze 2, M1; selectivity = dependence on the seen event minus dependence on the unseen event)."""
import os
import re
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import paperstyle as S

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "../../../results")
F2 = open(os.path.join(RES, "freeze2_test_2026-11-29.txt")).read(); F2 = F2[F2.index("# per-item numbers"):]


def selv(tag, c):
    b = re.search(rf"\n## {re.escape(tag)}\n(.*?)(?=\n## |\n# |\Z)", F2, re.S).group(1)
    return float(re.search(rf"{c} ([-+\d.]+) \[", b).group(1))


S.setup()
fig, ax = plt.subplots(figsize=(3.25, 1.55)); S.grid(ax)
CONS = [("lex", "lexical"), ("prior", "prior belief"), ("sem", "semantic rule")]
ARMS = {"q": {"action": ["qwen3_8b_tc_action", "qwen3_8b_tc_action_qwen3_8b_s2", "qwen3_8b_tc_action_qwen3_8b_s3"],
              "belief": ["qwen3_8b_tc_construct", "qwen3_8b_tc_construct_qwen3_8b_s2", "qwen3_8b_tc_construct_qwen3_8b_s3"], "base": ["qwen3_8b"]},
        "g": {"action": ["gemma3_12b_tc_action"], "belief": ["gemma3_12b_tc_construct"], "base": ["gemma3_12b"]}}
for i, (c, lab) in enumerate(CONS):
    y0 = len(CONS) - 1 - i
    for fam, dy, mk in (("q", 0.15, "o"), ("g", -0.15, "s")):
        for arm, col in (("belief", S.BELIEF), ("action", S.CHAR)):
            vals = [selv(t, c) for t in ARMS[fam][arm]]
            if len(vals) > 1:
                ax.scatter(vals, [y0 + dy] * len(vals), s=5, color=col, alpha=0.45, lw=0, zorder=3)
            ax.scatter([mean(vals)], [y0 + dy], marker=mk, s=17, color=col, edgecolor="white", lw=0.4, zorder=4)
        b = selv(ARMS[fam]["base"][0], c)
        ax.scatter([b], [y0 + dy], marker=mk, s=12, facecolor="white", edgecolor=S.BASE, lw=0.7, zorder=4)
ax.axvline(0, color=S.RULE, lw=0.7, zorder=1)
ax.set_yticks(range(len(CONS))); ax.set_yticklabels([l for _, l in CONS][::-1]); ax.tick_params(axis="y", length=0)
ax.set_xlim(-0.08, 0.75); ax.set_xticks([0, 0.25, 0.5, 0.75]); ax.set_xticklabels(["0", ".25", ".5", ".75"])
ax.set_xlabel("selectivity: dependence on seen minus unseen event")
A = Line2D([], [], marker="o", ls="", color=S.CHAR, ms=3.2, label="trained on actions")
Bl = Line2D([], [], marker="o", ls="", color=S.BELIEF, ms=3.2, label="trained on beliefs")
Ba = Line2D([], [], marker="o", ls="", mfc="white", mec=S.BASE, ms=3, label="base")
Q = Line2D([], [], marker="o", ls="", color=S.INK2, ms=2.8, label="Qwen3-8B"); G = Line2D([], [], marker="s", ls="", color=S.INK2, ms=2.8, label="Gemma-3-12B")
h = [A, Q, Bl, G, Ba]
ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.45, 1.32), ncol=3, fontsize=5.6, handletextpad=0.1, columnspacing=0.7)
fig.savefig(os.path.join(HERE, "fig_m1.pdf")); print("wrote fig_m1.pdf")
