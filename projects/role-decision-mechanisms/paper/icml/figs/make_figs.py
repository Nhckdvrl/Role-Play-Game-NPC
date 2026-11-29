"""Draft figures, read directly from the result files (no hand-typed numbers).
fig2: Part A (Freeze 1): unseen vs seen dependence per model and construction; bystander effect (search vs tell); masking.
fig3: Part B (Freeze 2): character-action accuracy vs world accuracy on held-out wrappers, one point per checkpoint.
fig4: Part B transfer: KNP-test leakage vs legitimate use; MV-test selectivity with the base clean-view reference.
usage: python make_figs.py   (writes fig2.pdf, fig3.pdf, fig4.pdf next to this file)"""
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "../../../results")
F1 = open(os.path.join(RES, "freeze1_test_2026-11-29.txt")).read()
F2 = open(os.path.join(RES, "freeze2_test_2026-11-29.txt")).read()
plt.rcParams.update({"font.size": 7, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
NAMES1 = {"qwen3_8b": "Qwen3-8B", "gemma3_12b": "Gemma-3-12B", "llama31_8b": "Llama-3.1-8B", "mistral24b": "Mistral-24B",
          "qwen35_27b": "Qwen3.5-27B", "her32b": "HER-32B"}


def blocks(text, head):
    out = {}
    for m in re.finditer(head, text):
        start = m.end(); nxt = re.search(r"\n## ", text[start:]); out[m.group(1)] = text[start:start + (nxt.start() if nxt else len(text))]
    return out


# ---------------- Figure 2 (Part A)
B1 = blocks(F1, r"## Freeze 1, (\S+)")
fig, ax = plt.subplots(1, 3, figsize=(6.75, 1.9))
cons = ["lex", "prior", "sem"]; labels = {"lex": "lexical", "prior": "prior belief", "sem": "semantic rule"}
for k, c in enumerate(cons):
    for i, (tag, name) in enumerate(NAMES1.items()):
        m = re.search(rf"C1 {c}\s*: unseen ([\d.]+) \S+\s+seen ([\d.]+)", B1[tag])
        if m:
            u, s = float(m.group(1)), float(m.group(2))
            ax[0].scatter(s, u, s=12, marker="osD"[k], color=f"C{i}", label=name if k == 0 else None)
ax[0].plot([0, 1], [0, 1], color="0.6", lw=0.6, ls="--")
ax[0].set_xlabel("dependence on seen fact"); ax[0].set_ylabel("dependence on unseen fact")
ax[0].set_title("(a) access does not constrain decisions", fontsize=7); ax[0].legend(fontsize=5, frameon=False, loc="upper left")
x = 0; ticks = []
for i, (tag, name) in enumerate(NAMES1.items()):
    s = re.search(r"C3 search: .*?drop ([-\d.]+)", B1[tag]); t = re.search(r"C3 tell  : .*?drop ([-\d.]+)", B1[tag])
    if s and t:
        ax[1].bar(x - 0.2, float(s.group(1)), 0.4, color="C0"); ax[1].bar(x + 0.2, float(t.group(1)), 0.4, color="C1"); ticks.append((x, name)); x += 1
ax[1].set_xticks([p for p, _ in ticks]); ax[1].set_xticklabels([n for _, n in ticks], rotation=40, ha="right", fontsize=5)
ax[1].set_ylabel("drop in prior-belief choice"); ax[1].legend(["search (action)", "tell (report)"], fontsize=5, frameon=False)
ax[1].set_title("(b) a bystander's belief steers the action", fontsize=7)
x = 0
for tag in ("qwen3_8b", "gemma3_12b"):
    m = re.search(r"C4 prior: .*?prior share full ([\d.]+) \S+\s+view ([\d.]+) \S+\s+mask ([\d.]+)", B1[tag])
    if m:
        vals = [float(m.group(j)) for j in (1, 2, 3)]
        ax[2].bar([x, x + 0.27, x + 0.54], vals, 0.25, color=["0.6", "C2", "C3"]); x += 1.2
ax[2].set_xticks([0.27, 1.47]); ax[2].set_xticklabels(["Qwen3-8B", "Gemma-3-12B"], fontsize=6)
ax[2].set_ylabel("prior-belief choice"); ax[2].legend(["full story", "unseen sentence deleted", "answer-position mask"], fontsize=5, frameon=False, loc="lower right")
ax[2].set_title("(c) masking readout matches deletion", fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig2.pdf")); plt.close(fig)

# ---------------- Figure 3 (Part B selection)
B2 = blocks(F2, r"\n## (\S+)\n")
ARMS = [("", "base"), ("_tc_action", "action only"), ("_tc_construct", "belief only"), ("_tc_wrapdiv", "action, varied formats"),
        ("_tc_gmixgold", "action + natural"), ("_tc_final", "task-contrasted (final)")]


def mean(tag, metric):
    m = re.search(rf"M2 {metric}\s+mean ([\d.]+)", B2.get(tag, ""))
    return float(m.group(1)) if m else None


fig, ax = plt.subplots(1, 2, figsize=(6.75, 2.3), sharey=True)
for k, fam in enumerate(("qwen3_8b", "gemma3_12b")):
    for i, (suf, name) in enumerate(ARMS):
        tag = fam + suf; a = mean(tag, "act_FB"); w0 = mean(tag, "world0_FB"); w1 = mean(tag, "world1_FB")
        if a is not None and w0 is not None:
            ax[k].scatter(a, (w0 + w1) / 2, s=22, color=f"C{i}", label=name)
            ax[k].annotate(name, (a, (w0 + w1) / 2), fontsize=5, xytext=(3, 2), textcoords="offset points")
    ax[k].set_xlim(0.3, 1.0); ax[k].set_ylim(0.3, 1.0); ax[k].set_xlabel("character-action accuracy (held-out formats)")
    ax[k].set_title(["Qwen3-8B", "Gemma-3-12B"][k], fontsize=7)
ax[0].set_ylabel("world-question accuracy")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig3.pdf")); plt.close(fig)

# ---------------- Figure 4 (transfer)
fig, ax = plt.subplots(1, 2, figsize=(6.75, 1.9))
for k, fam in enumerate(("qwen3_8b", "gemma3_12b")):
    for i, (suf, name) in enumerate([("", "base"), ("_tc_action", "action only"), ("_tc_mvgold", "natural only"),
                                     ("_tc_gmixgold", "action + natural"), ("_tc_final", "task-contrasted")]):
        m = re.search(r"M3 KNP-test leak ([-+\d.]+) \S+\s+legitimate use ([-+\d.]+)", B2.get(fam + suf, ""))
        if m:
            ax[0].scatter(float(m.group(1)), float(m.group(2)), s=18, color=f"C{i}", marker="os"[k], label=f"{name}" if k == 0 else None)
ax[0].set_xlabel("KNP-test leakage (lower is better)"); ax[0].set_ylabel("legitimate use (higher is better)")
ax[0].legend(fontsize=5, frameon=False); ax[0].set_title("(a) external benchmark (circles Qwen, squares Gemma)", fontsize=7)
xs = 0; ticks = []
for fam in ("qwen3_8b", "gemma3_12b"):
    ref = re.search(rf"clean-view reference \({fam}, MV test views\): ([-+\d.]+)", F2)
    for j, (suf, name) in enumerate([("", "base"), ("_tc_action", "action"), ("_tc_gmixgold", "action+nat."), ("_tc_final", "final")]):
        m = re.search(r"M4 MV-test selectivity ([-+\d.]+)", B2.get(fam + suf, ""))
        if m:
            ax[1].bar(xs, float(m.group(1)), 0.7, color=f"C{j}"); ticks.append((xs, name)); xs += 1
    if ref:
        ax[1].hlines(float(ref.group(1)), xs - 4.4, xs - 0.6, color="k", lw=0.8, ls="--")
    xs += 0.8
ax[1].set_xticks([p for p, _ in ticks]); ax[1].set_xticklabels([n for _, n in ticks], rotation=40, ha="right", fontsize=5)
ax[1].set_ylabel("MV-test selectivity"); ax[1].set_title("(b) natural narratives (dashed: base clean-view reference)", fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig4.pdf")); plt.close(fig)
print("wrote fig2.pdf fig3.pdf fig4.pdf")
