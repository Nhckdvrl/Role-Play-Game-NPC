#!/bin/bash
# usage: pipe.sh GPU TAG MODEL UTIL   (E33: generate reflections, then score)
PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/heart_refl
cd $S && CUDA_VISIBLE_DEVICES=$1 STYLE=pattern GPU_UTIL=$4 $PY -I gen_heart_reflect.py $3 $2 $D > $D/runs/gen_$2_pattern.log 2>&1 || exit 1
cd $HOME/rp_mech/lifechoice && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=8192 $PY score_abcd.py $3 $2 $D/refl_$2_pattern.jsonl $D/runs/refl_$2_pattern.jsonl > $D/runs/refl_$2_pattern.log 2>&1
echo done > $D/runs/done_pat_$2
