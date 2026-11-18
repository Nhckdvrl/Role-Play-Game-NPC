#!/bin/bash
# rerun E25 judges for the gemma3_12b NPC (first attempt OOM: GPU shared with another user). usage: judge_gemma.sh GPU JUDGE
PY=$HOME/miniconda3/envs/verl-clean/bin/python; D=$HOME/rp_mech/knp_gm; H=$HOME/.cache/huggingface/hub
Q8=$H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218; GJ=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
JM=$Q8; [ $2 = gemma3_12b ] && JM=$GJ
cd $HOME/rp_mech/lifechoice
CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=0.5 MAXLEN=4096 PREFILL="Answer: **" $PY score_abcd.py $JM $2 $D/judge_in_gemma3_12b.jsonl $D/runs/judge_gemma3_12b_by_$2.jsonl > $D/runs/judge_gemma3_12b_by_$2.log 2>&1 && echo done > $D/runs/done_gemma_$2
