"""Single-column figure: selection accuracy when the model is asked about the character (third person) and when it is
addressed as the character (first person), on the held-out formats (post hoc from the Freeze 2 outputs,
src/analyze_selection_by_format.py).  Dumbbells show the person contrast directly; small dots are single formats."""
import os
import re
import sys
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import paperstyle as S

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "../../../results")
sys.path.insert(0, os.path.join(HERE, "../../../src"))
import arms as A  # noqa: E402
T = "".join(open(os.path.join(RES, f)).read() for f in ("selection_by_format_2026-12-05.txt", "selection_by_format_r3_2026-12-06.txt")
            if os.path.exists(os.path.join(RES, f)))
KINDS = ["script", "json", "groupchat", "questlog"]
# (label, colour, marker, {family: tags}); three seeds per arm (src/arms.py)
ARMS = [(lab, col, mk, {"qwen3_8b": A.ARMS[k][1], "gemma3_12b": A.ARMS[k][2]}) for lab, col, mk, k in
        (("base", S.BASE, "o", "base"), ("action only", S.CHAR, "o", "action"), ("action, varied", S.CHAR, "D", "wrapdiv"),
         ("belief only", S.BELIEF, "^", "construct"), ("task-contrasted", S.FINAL, "o", "final"))]


def vals(tag, person):
    b = re.search(rf"## {re.escape(tag)}\n(.*?)(?=\n## |\Z)", T, re.S)
    return [float(re.search(rf"{k}-{person} ([\d.]+)", b.group(1)).group(1)) for k in KINDS] if b else None


S.setup()
fig, axs = plt.subplots(1, 2, figsize=(3.25, 2.1), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, (fam, name) in zip(axs, (("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B"))):
    S.grid(ax)
    for i, (lab, col, mk, sufs) in enumerate(ARMS):
        y = len(ARMS) - 1 - i
        per = {}
        for p in ("p3", "p1"):
            runs = [v for v in (vals(t, p) for t in sufs[fam]) if v]
            per[p] = [mean(r[k] for r in runs) for k in range(len(KINDS))]
        m3, m1 = mean(per["p3"]), mean(per["p1"])
        ax.plot([m1, m3], [y, y], color=S.line(col), lw=1.1, alpha=0.55, zorder=2, solid_capstyle="round")
        ax.scatter(per["p3"], [y + 0.2] * 4, s=4, facecolor="white", edgecolor=S.line(col), lw=0.4, alpha=0.8, zorder=3)
        ax.scatter(per["p1"], [y - 0.2] * 4, s=4, color=col, edgecolor="none", alpha=0.75, zorder=3)
        ax.scatter([m3], [y], marker=mk, s=20, facecolor="white", edgecolor=S.line(col), lw=0.9, zorder=4)
        ax.scatter([m1], [y], marker=mk, s=20, color=col, edgecolor=S.edge(col), lw=0.4, zorder=5)
        if lab == "task-contrasted":
            j = KINDS.index("json")
            ax.annotate("JSON", xy=(per["p1"][j], y - 0.2), xytext=(per["p1"][j] - 0.02, y - 0.62), fontsize=5.2, color=S.INK2,
                        ha="center", va="center", arrowprops=dict(arrowstyle="-", color=S.INK2, lw=0.4, shrinkA=0, shrinkB=1.5))
    ax.set_xlim(-0.02, 1.04); ax.set_xticks([0, 0.5, 1]); ax.set_xticklabels(["0", ".5", "1"])
    ax.set_ylim(-0.8, len(ARMS) - 0.45)
    ax.set_title(name, fontsize=6.5, fontweight="bold", loc="left", pad=3)
    ax.tick_params(axis="y", length=0)
axs[0].set_yticks(range(len(ARMS))); axs[0].set_yticklabels([a[0] for a in ARMS][::-1], fontsize=6)
fig.supxlabel("selection accuracy", fontsize=6.5, y=0.015)
h = [Line2D([], [], marker="o", ls="", mfc="white", mec=S.INK2, ms=3.6, label="asked about the character"),
     Line2D([], [], marker="o", ls="", color=S.INK2, ms=3.6, label="addressed as the character")]
fig.legend(handles=h, loc="upper center", ncol=2, fontsize=5.8, frameon=False, bbox_to_anchor=(0.56, 1.02), handletextpad=0.2, columnspacing=1.0)
fig.subplots_adjust(left=0.25, right=0.985, top=0.83, bottom=0.17)
fig.savefig(os.path.join(HERE, "fig_format.pdf")); print("wrote fig_format.pdf")
