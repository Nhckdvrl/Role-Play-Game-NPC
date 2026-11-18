#!/bin/bash
# E11 for one model. usage: [GPU_UTIL=..] pipe.sh GPU TAG MODEL
GPU=$1; T=$2; M=$3; PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/knp_locate; H=$HOME/.cache/huggingface/hub
QJ=$H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218; GJ=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
export CUDA_VISIBLE_DEVICES=$GPU GPU_UTIL=${GPU_UTIL:-0.85} MAXLEN=4096
L=$HOME/rp_mech/lifechoice
set -e
cd $L && $PY score_abcd.py $M $T $D/loo.jsonl $D/runs/loo_$T.jsonl > $D/runs/loo_$T.log 2>&1
cd $S && $PY -I build_knp_locate.py judge $D $T > $D/runs/build_$T.log 2>&1
cd $L && $PY score_abcd.py $M $T $D/k_$T.jsonl $D/runs/k_$T.jsonl > $D/runs/k_$T.log 2>&1
cd $S && $PY -I build_knp_locate.py act $D $T >> $D/runs/build_$T.log 2>&1
cd $L && $PY score_abcd.py $M $T $D/ab_$T.jsonl $D/runs/ab_$T.jsonl > $D/runs/ab_$T.log 2>&1
cd $S && $PY -I gen_knp_rewrite.py gen $M $T $D > $D/runs/gen_$T.log 2>&1
cd $L
PREFILL="Answer: **" $PY score_abcd.py $QJ qwen3_8b $D/judge_in_$T.jsonl $D/runs/judge_${T}_by_qwen3_8b.jsonl > $D/runs/judge_${T}_by_qwen3_8b.log 2>&1
PREFILL="Answer: **" $PY score_abcd.py $GJ gemma3_12b $D/judge_in_$T.jsonl $D/runs/judge_${T}_by_gemma3_12b.jsonl > $D/runs/judge_${T}_by_gemma3_12b.log 2>&1
echo done > $D/runs/done_$T
