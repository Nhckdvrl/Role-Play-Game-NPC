#!/bin/bash
D=$HOME/rp_mech/knp_dist; cd $HOME/rp_mech/lifechoice && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=4096 $HOME/miniconda3/envs/verl-clean/bin/python score_abcd.py $3 $2 $D/dist.jsonl $D/runs/dist_$2.jsonl > $D/runs/dist_$2.log 2>&1; echo done > $D/runs/done_$2
