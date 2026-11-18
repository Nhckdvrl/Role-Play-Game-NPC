#!/bin/bash
# E27c scale curve: Qwen3-14B then Qwen3-4B on one GPU. usage: scale.sh GPU
PY=$HOME/miniconda3/envs/verl-clean/bin/python; D=$HOME/rp_mech/knp_pos; H=$HOME/.cache/huggingface/hub
cd $HOME/rp_mech/lifechoice
for p in "qwen3_14b $H/models--Qwen--Qwen3-14B/snapshots/40c069824f4251a91eefaf281ebe4c544efd3e18" "qwen3_4b $H/models--Qwen--Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c"; do
  set -- $p
  CUDA_VISIBLE_DEVICES=$GPU GPU_UTIL=0.85 MAXLEN=4096 $PY score_abcd.py $2 $1 $D/pos.jsonl $D/runs/pos_$1.jsonl > $D/runs/pos_$1.log 2>&1
done
echo done > $D/runs/done_scale
