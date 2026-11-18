#!/bin/bash
D=$HOME/rp_mech/heart_order; cd $HOME/rp_mech/lifechoice && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=8192 $HOME/miniconda3/envs/verl-clean/bin/python score_abcd.py $3 $2 $D/order.jsonl $D/runs/order_$2.jsonl > $D/runs/order_$2.log 2>&1; echo done > $D/runs/done_$2
