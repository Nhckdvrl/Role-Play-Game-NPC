"""Main-text table: results on the held-out formats per training arm (false-belief cases), mean over three seeds.
Accuracy = mean probability of the correct option (src/analyze_freeze2.py); selection accuracy = action and world question both
right (src/analyze_diag7_joint.py); written = the same with free-form answers (src/score_freeform.py).
Arms and tags: src/arms.py.  -> paper/icml/tables/main_heldout_fmt.tex"""
from statistics import mean

from arms import ARMS, m2, sel, written

MAIN = ["base", "action", "wrapdiv", "gmixgold", "construct", "final"]
CONTROLS = ["wrap3", "wrap3fd", "wrap3sd"]


def cells(tags):
    act = mean(m2(t, "act_FB") for t in tags); world = mean((m2(t, "world0_FB") + m2(t, "world1_FB")) / 2 for t in tags)
    bel = mean(m2(t, "belief_FB") for t in tags); s = mean(sel(t)[0] for t in tags)
    w = [written(t) for t in tags]; w = [x for x in w if x is not None]
    return [f"{act:.2f}", f"{world:.2f}", f"{bel:.2f}", f"{s:.2f}", f"{mean(w):.2f}" if len(w) == len(tags) else "--"]


rows = []
for key in MAIN + CONTROLS:
    lab, qt, gt = ARMS[key]
    c = cells(qt) + cells(gt)
    if key == "final":
        c = [f"\\textbf{{{x}}}" for x in c]; lab = f"\\textbf{{{lab}}}"
    if key in CONTROLS:
        lab = "\\quad " + ("task-contrasted" if key == "wrap3" else lab)
    rows.append(f"{lab} & " + " & ".join(c[:5]) + " && " + " & ".join(c[5:]) + r" \\")
    if key == "base":
        rows.append(r"\addlinespace[2pt]")
    if key == "final":
        rows.append(r"\addlinespace[2pt]" + "\n" + r"\multicolumn{12}{@{}l}{\textit{without natural stories}} \\")
open("paper/icml/tables/main_heldout_fmt.tex", "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
