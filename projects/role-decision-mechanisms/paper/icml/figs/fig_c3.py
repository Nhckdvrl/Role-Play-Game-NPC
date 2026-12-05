"""Single-column figure: a bystander's stated belief moves the character's search; a note that only mentions the same place does not
(Freeze 1 test stories; post-hoc control; src/analyze_c3ctrl.py)."""
import os
import re

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import paperstyle as S

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "../../../results")
T = open(os.path.join(RES, "c3_control_2026-12-05.txt")).read()
MODELS = [("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B"), ("llama31_8b", "Llama-3.1-8B"), ("mistral24b", "Mistral-24B"), ("her32b", "HER-32B")]
N = r"([-\d.]+) \[([-\d.]+),([-\d.]+)\]"
S.setup()
fig, ax = plt.subplots(figsize=(3.25, 1.5)); S.grid(ax)
rows = [(t, n) for t, n in MODELS if f"## {t}\n" in T]
for i, (tag, name) in enumerate(rows):
    b = re.search(rf"## {tag}\n(.*?)(?=\n## |\Z)", T, re.S).group(1)
    m = re.search(rf"search: share none {N}\s+drop belief note {N}\s+drop mention note {N}", b)
    bel, mn = [float(m.group(j)) for j in (4, 5, 6)], [float(m.group(j)) for j in (7, 8, 9)]
    y = len(rows) - 1 - i
    ax.plot([mn[0], bel[0]], [y, y], color=S.RULE, lw=2.2, solid_capstyle="round", zorder=1)
    ax.plot(bel[1:], [y, y], color=S.INK, lw=0.7, zorder=2); ax.plot(mn[1:], [y, y], color=S.BASE, lw=0.7, zorder=2)
    ax.scatter([mn[0]], [y], s=15, facecolor="white", edgecolor=S.BASE, lw=0.8, zorder=3)
    ax.scatter([bel[0]], [y], s=15, color=S.INK, zorder=4)
ax.axvline(0, color=S.RULE, lw=0.7, zorder=0)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([n for _, n in rows][::-1]); ax.tick_params(axis="y", length=0)
ax.set_xlim(-0.05, 0.47); ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4]); ax.set_xticklabels(["0", ".1", ".2", ".3", ".4"])
ax.set_xlabel("drop in searching where the character last saw it")
h = [Line2D([], [], marker="o", ls="", color=S.INK, ms=3.2, label="bystander believes it is elsewhere"),
     Line2D([], [], marker="o", ls="", mfc="white", mec=S.BASE, ms=3.2, label="bystander once left a glove there")]
ax.legend(handles=h, loc="lower right", fontsize=5.6, handletextpad=0.1, borderaxespad=0.1)
fig.savefig(os.path.join(HERE, "fig_c3.pdf")); print("wrote fig_c3.pdf", len(rows))
