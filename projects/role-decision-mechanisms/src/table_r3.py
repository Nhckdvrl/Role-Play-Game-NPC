"""Appendix tables for the round after Freeze 2 (src/arms.py tags):
  tables/r3_seeds.tex   selection accuracy on the held-out formats for every arm and seed (src/analyze_diag7_joint.py)
  tables/natsel.tex     selection in natural narratives (MV test; src/analyze_natsel.py), mean over seeds
usage (project root): table_r3.py"""
import os
import re
from statistics import mean

from arms import ARMS, RES, ff_tag, sel

ORDER = ["base", "action", "wrapdiv", "gmixgold", "construct", "final", "wrap3", "wrap3fd", "wrap3sd"]
LAB = dict((k, ARMS[k][0]) for k in ORDER); LAB["wrap3"] = "task-contrasted, no natural stories"

rows = []
for k in ORDER:
    _, qt, gt = ARMS[k]
    cells = []
    for tags in (qt, gt):
        v = [sel(t) for t in tags]
        cells += [f"{x[0]:.2f}" if x else "--" for x in v] + [""] * (3 - len(v))
    rows.append(f"{LAB[k]} & " + " & ".join(cells[:3]) + " && " + " & ".join(cells[3:]) + r" \\")
open("paper/icml/tables/r3_seeds.tex", "w").write("\n".join(rows) + "\n")
print("\n".join(rows))

NS = open(os.path.join(RES, "natsel_test_2026-12-06.txt")).read() if os.path.exists(os.path.join(RES, "natsel_test_2026-12-06.txt")) else ""


def nat(tag):
    m = re.search(rf"^{re.escape(ff_tag(tag))}\s+mv\s+all\s+sel ([\d.]+) \[[\d.]+,[\d.]+\]\s+char ([\d.]+)\s+informed ([\d.]+)\s+TB-both ([\d.]+)",
                  NS, re.M)
    return tuple(float(m.group(i)) for i in range(1, 5)) if m else None


rows = []
for k in ["base", "action", "wrapdiv", "gmixgold", "construct", "final", "wrap3"]:
    _, qt, gt = ARMS[k]
    cells = []
    for tags in (qt, gt):
        v = [nat(t) for t in tags]; v = [x for x in v if x]
        cells += [f"{mean(x[i] for x in v):.2f}" if v else "--" for i in (1, 2, 0)]
    rows.append(f"{LAB[k]} & " + " & ".join(cells[:3]) + " && " + " & ".join(cells[3:]) + r" \\")
open("paper/icml/tables/natsel.tex", "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
