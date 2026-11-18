#!/bin/bash
# wait for the step-5 API generation, then judge with both story-blind judges on local GPUs 0 and 1
PY=$HOME/miniconda3/envs/verl-clean/bin/python; D=$HOME/rp_mech/knp_gm; H=$HOME/.cache/huggingface/hub
Q8=$H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218; GJ=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
until grep -q "wrote step5" $D/runs/api_step5.log; do sleep 60; done
cd $HOME/rp_mech/lifechoice
CUDA_VISIBLE_DEVICES=0 GPU_UTIL=0.85 MAXLEN=4096 PREFILL="Answer: **" $PY score_abcd.py $Q8 qwen3_8b $D/judge_in_step5.jsonl $D/runs/judge_step5_by_qwen3_8b.jsonl > $D/runs/judge_step5_by_qwen3_8b.log 2>&1 &
CUDA_VISIBLE_DEVICES=1 GPU_UTIL=0.85 MAXLEN=4096 PREFILL="Answer: **" $PY score_abcd.py $GJ gemma3_12b $D/judge_in_step5.jsonl $D/runs/judge_step5_by_gemma3_12b.jsonl > $D/runs/judge_step5_by_gemma3_12b.log 2>&1 &
wait; echo done > $D/runs/done_step5
