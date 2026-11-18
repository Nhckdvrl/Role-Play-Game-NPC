#!/bin/bash
# E33b: own-model K on kmem/ksum, then Gemma-12B as a fixed reader. usage: sumk.sh GPU TAG MODEL
PY=$HOME/miniconda3/envs/verl-clean/bin/python; D=$HOME/rp_mech/heart_refl; H=$HOME/.cache/huggingface/hub
GJ=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
cd $HOME/rp_mech/lifechoice
CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=0.85 MAXLEN=8192 $PY score_abcd.py $3 $2 $D/sumk_$2.jsonl $D/runs/sumk_$2_by_self.jsonl > $D/runs/sumk_$2_by_self.log 2>&1
CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=0.85 MAXLEN=8192 $PY score_abcd.py $GJ gemma3_12b $D/sumk_$2.jsonl $D/runs/sumk_$2_by_gemma.jsonl > $D/runs/sumk_$2_by_gemma.log 2>&1
echo done > $D/runs/done_sumk_$2
