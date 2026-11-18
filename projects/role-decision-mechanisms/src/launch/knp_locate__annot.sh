#!/bin/bash
# usage: annot.sh GPU TAG MODEL UTIL   (E32)
D=$HOME/rp_mech/knp_locate; cd $HOME/rp_mech/lifechoice && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=4096 $HOME/miniconda3/envs/verl-clean/bin/python score_abcd.py $3 $2 $D/ab_annot.jsonl $D/runs/annot_$2.jsonl > $D/runs/annot_$2.log 2>&1; echo done > $D/runs/done_annot_$2
