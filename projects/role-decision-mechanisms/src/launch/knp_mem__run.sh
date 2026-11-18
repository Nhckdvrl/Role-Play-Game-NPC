#!/bin/bash
# usage: run.sh GPU TAG MODEL UTIL [WAITFILE]  (E29)
[ -n "$5" ] && until [ -f "$5" ]; do sleep 60; done
D=$HOME/rp_mech/knp_mem; cd $HOME/rp_mech/lifechoice && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=4096 $HOME/miniconda3/envs/verl-clean/bin/python score_abcd.py $3 $2 $D/mem.jsonl $D/runs/mem_$2.jsonl > $D/runs/mem_$2.log 2>&1; echo done > $D/runs/done_$2
