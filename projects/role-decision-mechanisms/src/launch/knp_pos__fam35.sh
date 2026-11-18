#!/bin/bash
# E27c extra families. usage: fam.sh GPU TAG MODEL ENV
D=$HOME/rp_mech/knp_pos; cd $HOME/rp_mech/lifechoice && CUDA_VISIBLE_DEVICES=$1 VLLM_WORKER_MULTIPROC_METHOD=fork VLLM_USE_FLASHINFER_SAMPLER=0 GPU_UTIL=0.85 MAXLEN=4096 $HOME/miniconda3/envs/$4/bin/python score_abcd_main.py $3 $2 $D/pos.jsonl $D/runs/pos_$2.jsonl > $D/runs/pos_$2.log 2>&1; echo done > $D/runs/done_fam_$2
