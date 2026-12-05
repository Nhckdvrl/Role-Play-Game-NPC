#!/bin/bash
# Collect the post-hoc round (added seeds, the two controls, natural-narrative selection) into results/*_r3_2026-12-06.txt
# and regenerate the tables and figures.  Run from the project root after ~/rp_mech/r3 (train + pass 2) has finished.
set -e
PY=python3; VP=$HOME/miniconda3/envs/vla/bin/python
for f in $HOME/rp_mech/r3/runs/{diag7,knp,m2,m3,mvbase,mvflip}_*.jsonl; do b=$(basename $f); [ -e $HOME/rp_mech/freeze2/runs/$b ] || ln -s $f $HOME/rp_mech/freeze2/runs/$b; done
for f in $HOME/rp_mech/r3/runs/diag8_*.jsonl; do b=$(basename $f); [ -e $HOME/rp_mech/diag8/runs/$b ] || ln -s $f $HOME/rp_mech/diag8/runs/$b; done
Q=$(awk '$2=="qwen3_8b"{print $2"_tc_"$1"_s"$4}' $HOME/rp_mech/r3/jobs.txt | tr '\n' ' ')
G=$(awk '$2=="gemma3_12b"{print $2"_tc_"$1"_s"$4}' $HOME/rp_mech/r3/jobs.txt | tr '\n' ' ')
{ echo "# Post-hoc round after the Freeze 2 run (2026-12-05/06): added seeds and the two controls, scored once on the Freeze 2 test sets."
  echo "# per-item numbers: src/analyze_freeze2.py"
  $PY src/analyze_freeze2.py qwen3_8b $Q; $PY src/analyze_freeze2.py gemma3_12b $G; } > results/freeze2_r3_2026-12-06.txt
$PY src/analyze_diag7_joint.py $Q $G > results/diag7_joint_r3_2026-12-06.txt
$PY src/analyze_selection_by_format.py $Q $G > results/selection_by_format_r3_2026-12-06.txt
$PY src/analyze_diag8.py $Q $G > results/diag8_json_residual_r3_2026-12-06.txt
$PY src/report_freeform.py results/freeform_r3_2026-12-06.txt > /dev/null
P2=$(awk '{print $1}' $HOME/rp_mech/r3/p2jobs.txt | tr '\n' ' ')
{ echo "# Perspective selection in natural narratives (MV test split; src/build_natsel.py, analyze_natsel.py; post hoc, run once)."
  $PY src/analyze_natsel.py test $HOME/rp_mech/natsel/runs $P2; } > results/natsel_test_2026-12-06.txt
$PY src/table_main.py; $PY src/table_m1.py
cd paper/icml/figs && for f in fig_partB fig_format fig_transfer; do $VP $f.py; done
