#!/bin/bash
# finish E24 after E23 frees local GPUs: Gemma generation (+2 judges) on GPU0; Gemma judge for the other three on GPU1-3.
PY=$HOME/miniconda3/envs/verl-clean/bin/python; D=$HOME/rp_mech/knp_dialog; H=$HOME/.cache/huggingface/hub
GJ=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
until [ -f $HOME/rp_mech/knp_locate/runs/done_e23 ]; do sleep 60; done
cd $D && ./pipe_t.sh 0 gemma3_12b_told $GJ 0.85 &
cd $HOME/rp_mech/lifechoice; g=1
for T in qwen3_8b_told llama31_8b_told mistral24b_told; do
  CUDA_VISIBLE_DEVICES=$g GPU_UTIL=0.85 MAXLEN=4096 PREFILL="Answer: **" $PY score_abcd.py $GJ gemma3_12b $D/judge_in_$T.jsonl $D/runs/judge_${T}_by_gemma3_12b.jsonl > $D/runs/judge_${T}_by_gemma3_12b.log 2>&1 &
  g=$((g+1)); done
wait; echo done > $D/runs/E24_DONE
