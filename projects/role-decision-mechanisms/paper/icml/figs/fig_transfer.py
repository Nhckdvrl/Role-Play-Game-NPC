"""Figure 5: (a) with natural gold data, the gains carry to an external benchmark (KNP-test leakage vs legitimate use);
(b) one framing cue remains: naming the character after the story pulls trained models to the character's view (diag8, exploratory)."""
import os
import re
import sys
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

import paperstyle as S

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "../../../results")
sys.path.insert(0, os.path.join(HERE, "../../../src"))
import arms as A  # noqa: E402
F2 = A.F2
D8 = "".join(open(os.path.join(RES, f)).read() for f in ("diag8_json_residual_2026-11-29.txt", "diag8_json_residual_r3_2026-12-06.txt")
             if os.path.exists(os.path.join(RES, f)))
N = r"([-+\d.]+) \[([-+\d.]+),([-+\d.]+)\]"


def knp(tag):   # mean over the arm's seeds when tag is a list
    if isinstance(tag, list):
        v = [knp(t) for t in tag]; return [mean(x[i] for x in v) for i in range(6)]
    b = re.search(rf"\n## {re.escape(tag)}\n(.*?)(?=\n## |\n# |\Z)", F2, re.S).group(1)
    m = re.search(rf"M3 KNP-test leak {N}\s+legitimate use {N}", b)
    return [float(m.group(i)) for i in range(1, 7)]


def d8(tag, cell):
    if isinstance(tag, list):
        v = [d8(t, cell) for t in tag]; v = [x for x in v if x is not None]; return mean(v)
    b = re.search(rf"## {re.escape(tag)}\n(.*?)(?=\n## |\Z)", D8, re.S)
    return float(re.search(rf"^\s+{re.escape(cell)}\s+([\d.]+)", b.group(1), re.M).group(1)) if b else None


S.setup()
fig = plt.figure(figsize=(6.75, 1.8))
gs = fig.add_gridspec(1, 4, width_ratios=[0.8, 0.8, 0.62, 1.0], wspace=0.18)
ARMS = [("action", "action only", S.CHAR, "o"), ("gmixgold", "action + natural", S.CHAR, "D"), ("final", "task-contrasted", S.FINAL, "o")]
FAMK = {"qwen3_8b": 1, "gemma3_12b": 2}
LAB = {"qwen3_8b": {"base": (0.006, -0.022, "left"), "action only": (0.006, 0.02, "left"), "action + natural": (-0.01, 0.03, "right"),
                    "task-contrasted": (0.01, -0.025, "left")},
       "gemma3_12b": {"base": (0.006, -0.022, "left"), "action only": (-0.006, 0.03, "center"), "action + natural": (0.006, -0.03, "left"),
                      "task-contrasted": (0.006, 0.03, "left")}}
for k, (fam, name) in enumerate((("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B"))):
    ax = fig.add_subplot(gs[0, k]); S.grid(ax, "both")
    ax.add_patch(Rectangle((-0.04, 0.35), 0.11, 0.17, color=S.FINAL, alpha=0.07, lw=0, zorder=0))
    b = knp(fam)
    ax.scatter([b[0]], [b[3]], s=20, color=S.BASE, edgecolor=S.BASE_EDGE, lw=0.4, zorder=4)
    dx, dy, ha = LAB[fam]["base"]; ax.text(b[0] + dx, b[3] + dy, "base", fontsize=5.8, color=S.INK2, ha=ha, va="center")
    for suf, lab, col, mk in ARMS:
        v = knp(A.ARMS[suf][FAMK[fam]])
        ax.annotate("", xy=(v[0], v[3]), xytext=(b[0], b[3]), arrowprops=dict(arrowstyle="-|>", color=col, lw=0.7, alpha=0.6, mutation_scale=5, shrinkA=3, shrinkB=3), zorder=2)
        ax.scatter([v[0]], [v[3]], marker=mk, s=20 if mk == "o" else 15, color=col, edgecolor="white", lw=0.4, zorder=5)
        dx, dy, ha = LAB[fam][lab]; ax.text(v[0] + dx, v[3] + dy, lab, fontsize=5.6, color=col, ha=ha, va="center")
    ax.set_xlim(-0.04, 0.22); ax.set_ylim(0.15, 0.52); ax.set_xticks([0, 0.1, 0.2]); ax.set_xticklabels(["0", ".1", ".2"])
    ax.set_yticks([0.2, 0.3, 0.4, 0.5]); ax.set_yticklabels([".2", ".3", ".4", ".5"] if k == 0 else [])
    ax.text(-0.035, 0.515, "goal", fontsize=5.6, color=S.FINAL, ha="left", va="top")
    ax.set_title(name, fontsize=7, fontweight="normal", loc="center")
    if k == 0:
        ax.set_ylabel("use of facts the character saw"); ax.text(-0.02, 1.16, "(a) KNP-test: less leakage, more legitimate use", transform=ax.transAxes, fontsize=7.5, fontweight="bold")
        ax.set_xlabel("leakage of facts the character cannot know", x=1.1)
# ---- (b) identity cue position (JSON, 'you are' field), world accuracy before vs after the story
ax = fig.add_subplot(gs[0, 3]); S.grid(ax)
ROWS = [("qwen3_8b", "Qwen3-8B base", S.BASE), ("gemma3_12b", "Gemma-3-12B base", S.BASE),
        (A.ARMS["action"][1], "Qwen3-8B action only", S.CHAR), (A.ARMS["construct"][2], "Gemma-3-12B belief only", S.BELIEF),
        (A.ARMS["final"][1], "Qwen3-8B task-contrasted", S.FINAL), (A.ARMS["final"][2], "Gemma-3-12B task-contrasted", S.FINAL)]
for i, (tag, lab, col) in enumerate(ROWS):
    y = len(ROWS) - 1 - i
    pre, post = d8(tag, "json-you-pre"), d8(tag, "json-you-post")
    ax.annotate("", xy=(post, y), xytext=(pre, y), arrowprops=dict(arrowstyle="-|>", color=S.line(col), lw=0.8, mutation_scale=6, shrinkA=2.5, shrinkB=2.5), zorder=2)
    ax.scatter([pre], [y], s=16, facecolor="white", edgecolor=S.line(col), lw=0.8, zorder=3)
    ax.scatter([post], [y], s=16, color=col, edgecolor=S.edge(col), lw=0.4, zorder=4)
ax.set_yticks(range(len(ROWS))); ax.set_yticklabels([r[1] for r in ROWS][::-1]); ax.tick_params(axis="y", length=0)
ax.set_xlim(0, 1.02); ax.set_xticks([0, 0.25, 0.5, 0.75, 1]); ax.set_xticklabels(["0", ".25", ".5", ".75", "1"])
ax.set_xlabel("world-question accuracy")
ax.set_title("(b) Naming the character after the story", pad=10)
ax.legend(handles=[Line2D([], [], marker="o", ls="", mfc="white", mec=S.INK2, ms=3.2, label="named before the story"),
                   Line2D([], [], marker="o", ls="", color=S.INK2, ms=3.2, label="named after, next to the question")],
          loc="upper left", fontsize=5.8, handletextpad=0.1, borderaxespad=0.1)
fig.savefig(os.path.join(HERE, "fig_transfer.pdf")); print("wrote fig_transfer.pdf")
