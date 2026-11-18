#!/bin/bash
# usage: pipe.sh GPU TAG MODEL UTIL
PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/knp_dialog; H=$HOME/.cache/huggingface/hub
Q8=$H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218; GJ=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
cd $S && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 FILTERED=allsent_th32 $PY -I gen_knp_dialog.py gen $3 $2 $D > $D/runs/gen_$2.log 2>&1 || exit 1
cd $HOME/rp_mech/lifechoice
for J in qwen3_8b gemma3_12b; do JM=$Q8; [ $J = gemma3_12b ] && JM=$GJ
  CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=0.85 MAXLEN=4096 PREFILL="Answer: **" $PY score_abcd.py $JM $J $D/judge_in_$2.jsonl $D/runs/judge_$2_by_$J.jsonl > $D/runs/judge_$2_by_$J.log 2>&1; done
echo done > $D/runs/done_$2
