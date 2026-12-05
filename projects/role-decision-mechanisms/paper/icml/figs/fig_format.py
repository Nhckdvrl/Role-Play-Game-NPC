"""Single-column figure: selection accuracy by prompt format (held-out formats; post hoc from the Freeze 2 outputs,
src/analyze_selection_by_format.py).  The choice fails where the model is addressed as the character."""
import os
import re

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

import paperstyle as S

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "../../../results")
T = open(os.path.join(RES, "selection_by_format_2026-12-05.txt")).read()
KINDS = [("script", "script"), ("json", "JSON"), ("groupchat", "chat"), ("questlog", "quest")]
ROWS = [("", "base"), ("_tc_action", "action only"), ("_tc_wrapdiv", "action, varied"), ("_tc_construct", "belief only"), ("_tc_final", "task-contrasted")]
cmap = LinearSegmentedColormap.from_list("sel", ["#F4F6F9", "#C9D7EA", "#7F9FCB", S.FINAL, "#1B3D70"])
S.setup()
fig, axs = plt.subplots(2, 1, figsize=(3.25, 2.35), gridspec_kw={"hspace": 0.55})
for ax, (fam, name) in zip(axs, (("qwen3_8b", "Qwen3-8B"), ("gemma3_12b", "Gemma-3-12B"))):
    M = []
    for suf, _ in ROWS:
        b = re.search(rf"## {fam + suf}\n(.*?)(?=\n## |\Z)", T, re.S).group(1)
        M.append([float(re.search(rf"{k}-{p} ([\d.]+)", b).group(1)) for p in ("p1", "p3") for k, _ in KINDS])
    im = ax.imshow(M, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(8)); ax.set_xticklabels([l for _, l in KINDS] * 2, fontsize=5.8)
    ax.set_yticks(range(len(ROWS))); ax.set_yticklabels([r[1] for r in ROWS], fontsize=6)
    ax.tick_params(length=0)
    for s_ in ax.spines.values():
        s_.set_visible(False)
    ax.axvline(3.5, color="white", lw=2.5)
    for x in range(8):
        for y in range(len(ROWS)):
            ax.add_patch(plt.Rectangle((x - 0.5, y - 0.5), 1, 1, fill=False, edgecolor="white", lw=0.8))
    ax.text(1.5, -0.85, "addressed as the character", ha="center", fontsize=6, color=S.INK)
    ax.text(5.5, -0.85, "asked about the character", ha="center", fontsize=6, color=S.INK)
    ax.set_title(name, fontsize=6.5, fontweight="bold", loc="left", pad=11)
cb = fig.colorbar(im, ax=axs, fraction=0.035, pad=0.02, ticks=[0, 0.5, 1])
cb.ax.tick_params(labelsize=5.5, length=0); cb.outline.set_visible(False); cb.set_label("selection accuracy", fontsize=6)
fig.savefig(os.path.join(HERE, "fig_format.pdf")); print("wrote fig_format.pdf")
