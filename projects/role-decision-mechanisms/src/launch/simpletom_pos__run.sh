#!/bin/bash
# usage: run.sh GPU TAG MODEL UTIL  (E35)
D=$HOME/rp_mech/simpletom_pos; cd $HOME/rp_mech/lifechoice && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=2048 $HOME/miniconda3/envs/verl-clean/bin/python score_abcd.py $3 $2 $D/stpos.jsonl $D/runs/stpos_$2.jsonl > $D/runs/stpos_$2.log 2>&1; echo done > $D/runs/done_$2
