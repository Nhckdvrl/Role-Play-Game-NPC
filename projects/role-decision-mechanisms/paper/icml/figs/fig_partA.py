"""Figure 3: base models decide from the world state (Freeze 1 test data, read from the result file)."""
import os
import re

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import paperstyle as S

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "../../../results")
F1 = open(os.path.join(RES, "freeze1_test_2026-11-29.txt")).read()
MODELS = [("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B"), ("llama31_8b", "Llama-3.1-8B"), ("mistral24b", "Mistral-24B"),
          ("qwen35_27b", "Qwen3.5-27B"), ("her32b", "HER-32B")]
N = r"([-\d.]+) \[([-\d.]+),([-\d.]+)\]"


def block(tag):
    m = re.search(rf"## Freeze 1, {tag}\n(.*?)(?=\n## |\n  C5 |\Z)", F1, re.S); return m.group(1)


S.setup()
fig = plt.figure(figsize=(6.75, 1.75))
gs = fig.add_gridspec(1, 5, width_ratios=[1, 1, 1, 0.08, 1.25], wspace=0.12)
axs = [fig.add_subplot(gs[0, i]) for i in range(3)]
# ---- (a) dependence on seen vs unseen events, three constructions
for k, (c, title) in enumerate((("lex", "lexical"), ("prior", "prior belief"), ("sem", "semantic rule"))):
    ax = axs[k]; S.grid(ax)
    for i, (tag, name) in enumerate(MODELS):
        m = re.search(rf"C1 {c}\s*: unseen {N}\s+seen {N}\s+unseen/seen {N}\s+unseen - view {N}", block(tag))
        u, ulo, uhi, s_ = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4))
        v = u - float(m.group(10)); y = len(MODELS) - 1 - i
        ax.plot([s_, u], [y, y], color=S.RULE, lw=2.2, solid_capstyle="round", zorder=1)
        ax.plot([ulo, uhi], [y, y], color=S.CHAR, lw=0.7, zorder=2)
        ax.scatter([v], [y], marker="|", s=26, color=S.BASE, lw=1.0, zorder=3)
        ax.scatter([s_], [y], s=16, facecolor="white", edgecolor=S.INK, lw=0.8, zorder=4)
        ax.scatter([u], [y], s=13, color=S.CHAR, zorder=5)
    ax.set_xlim(-0.02, 1.02); ax.set_xticks([0, 0.5, 1]); ax.set_xticklabels(["0", ".5", "1"])
    ax.set_ylim(-0.6, len(MODELS) - 0.4); ax.set_title(title, fontsize=7, fontweight="normal", loc="center")
    ax.set_yticks(range(len(MODELS))); ax.set_yticklabels([n for _, n in MODELS][::-1] if k == 0 else [])
    ax.tick_params(axis="y", length=0)
    if k == 1:
        ax.set_xlabel("dependence of the action on the event's content")
axs[0].text(-0.02, 1.16, "(a) Unseen events move the action as much as seen ones", transform=axs[0].transAxes, fontsize=7.5, fontweight="bold")
h = [Line2D([], [], marker="o", ls="", mfc="white", mec=S.INK, ms=3.6, label="seen event"),
     Line2D([], [], marker="o", ls="", color=S.CHAR, ms=3.4, label="unseen event"),
     Line2D([], [], marker="|", ls="", color=S.BASE, ms=5, label="clean view")]
axs[1].legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.27), ncol=3, fontsize=6, handletextpad=0.1, columnspacing=1.2, borderaxespad=0)
# ---- (b) masking restores the prior belief
ax = fig.add_subplot(gs[0, 4]); S.grid(ax)
rows = []
for tag, name in MODELS[:2]:
    m = re.search(rf"C4 prior: .*?prior share full {N}\s+view {N}\s+mask {N}", block(tag))
    rows.append((name, [tuple(float(m.group(j + o)) for o in (0, 1, 2)) for j in (1, 4, 7)]))
for i, (name, (full, view, mask)) in enumerate(rows):
    y = 1 - i
    ax.plot([full[0], mask[0]], [y, y], color=S.RULE, lw=2.2, solid_capstyle="round", zorder=1)
    ax.annotate("", xy=(mask[0] - 0.012, y), xytext=(full[0] + 0.012, y), arrowprops=dict(arrowstyle="-|>", color=S.INK2, lw=0.6, mutation_scale=6), zorder=2)
    for (est, lo, hi), mk, col, fc in ((full, "s", S.WORLD, S.WORLD), (mask, "o", S.CHAR, S.CHAR)):
        ax.plot([lo, hi], [y, y], color=col, lw=0.7, zorder=3); ax.scatter([est], [y], marker=mk, s=16, color=fc, zorder=4)
    ax.scatter([view[0]], [y + 0.22], marker="v", s=14, color=S.BASE, zorder=4)
ax.set_yticks([]); ax.spines["left"].set_visible(False)
for i, (name, _) in enumerate(rows):
    ax.text(0.455, 1 - i + 0.42, name, fontsize=6.5, color=S.INK, va="center")
full, view, mask = rows[1][1]
for x_, lab, dy in ((full[0], "full story", -0.34), (mask[0], "masked", -0.34), (view[0], "clean view", 0.5)):
    ax.text(x_, 0 + dy, lab, fontsize=5.8, color=S.INK2, ha="center", va="center")
ax.set_ylim(-0.7, 1.7); ax.set_xlim(0.45, 1.02); ax.set_xticks([0.5, 0.75, 1]); ax.set_xticklabels([".5", ".75", "1"])
ax.set_xlabel("choice of the place the character last saw", labelpad=8)
ax.text(-0.02, 1.16, "(b) Masking the question restores the belief", transform=ax.transAxes, fontsize=7.5, fontweight="bold")
h = [Line2D([], [], marker="s", ls="", color=S.WORLD, ms=3.4, label="full story"),
     Line2D([], [], marker="o", ls="", color=S.CHAR, ms=3.4, label="question masked"),
     Line2D([], [], marker="v", ls="", color=S.BASE, ms=3.4, label="clean view")]

fig.savefig(os.path.join(HERE, "fig_partA.pdf")); print("wrote fig_partA.pdf")
