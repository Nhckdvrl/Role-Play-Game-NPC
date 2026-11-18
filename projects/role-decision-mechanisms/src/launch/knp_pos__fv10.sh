#!/bin/bash
# fvcrc10: E27c A/B scoring (5 models incl. Qwen3-32B) + E26 gemma-NPC judges
PY=$HOME/miniconda3/envs/verl-clean/bin/python; L=$HOME/rp_mech/lifechoice; D=$HOME/rp_mech/knp_pos
Q8=/home/xiang/.cache/huggingface/hub/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218
Q32=/home/xiang/.cache/huggingface/hub/models--Qwen--Qwen3-32B/snapshots/9216db5781bf21249d130ec9da846c4624c16137
LL=/home/xiang/.cache/huggingface/hub/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77
GJ=/home/xiang/.cache/huggingface/hub/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
MS=/home/xiang/.cache/huggingface/hub/models--mistralai--Mistral-Small-24B-Instruct-2501/snapshots/9527884be6e5616bdd54de542f9ae13384489724
ab() { cd $L && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=4096 $PY score_abcd.py $3 $2 $D/pos.jsonl $D/runs/pos_$2.jsonl > $D/runs/pos_$2.log 2>&1; }
j26() { cd $L && CUDA_VISIBLE_DEVICES=2 GPU_UTIL=0.45 MAXLEN=4096 PREFILL="Answer: **" $PY score_abcd.py $2 $1 $HOME/rp_mech/knp_gm2/judge_in_gemma3_12b.jsonl $HOME/rp_mech/knp_gm2/runs/judge_gemma3_12b_by_$1.jsonl > $HOME/rp_mech/knp_gm2/runs/judge_gemma3_12b_by_$1.log 2>&1; }
( ab 3 qwen3_32b $Q32 0.9 ) &
( ab 1 mistral24b $MS 0.7 ) &
( ab 0 qwen3_8b $Q8 0.45; ab 0 llama31_8b $LL 0.45 ) &
( ab 2 gemma3_12b $GJ 0.45; j26 qwen3_8b $Q8; j26 gemma3_12b $GJ ) &
wait; echo done > $D/runs/ALL_DONE
