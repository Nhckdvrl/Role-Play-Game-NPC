#!/bin/bash
# local 4 GPUs: E26 missing judges (GPU0), E27 A/B scoring + E27b dialogue (GPU1-3)
PY=$HOME/miniconda3/envs/verl-clean/bin/python; L=$HOME/rp_mech/lifechoice; D=$HOME/rp_mech/knp_label
Q8=/home/xiang/.cache/huggingface/hub/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218
LL=/home/xiang/.cache/huggingface/hub/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77
GJ=/home/xiang/.cache/huggingface/hub/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
MS=/home/xiang/.cache/huggingface/hub/models--mistralai--Mistral-Small-24B-Instruct-2501/snapshots/9527884be6e5616bdd54de542f9ae13384489724
ab() { cd $L && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=0.85 MAXLEN=4096 $PY score_abcd.py $3 $2 $D/label.jsonl $D/runs/label_$2.jsonl > $D/runs/label_$2.log 2>&1; }
j26() { cd $L && CUDA_VISIBLE_DEVICES=0 GPU_UTIL=0.85 MAXLEN=4096 PREFILL="Answer: **" $PY score_abcd.py $3 $2 $HOME/rp_mech/knp_gm2/judge_in_$1.jsonl $HOME/rp_mech/knp_gm2/runs/judge_$1_by_$2.jsonl > $HOME/rp_mech/knp_gm2/runs/judge_$1_by_$2.log 2>&1; }
( j26 llama31_8b qwen3_8b $Q8; j26 llama31_8b gemma3_12b $GJ; j26 qwen3_8b gemma3_12b $GJ; echo done > $D/runs/done_j26 ) &
( ab 1 qwen3_8b $Q8; ab 1 llama31_8b $LL; cd $HOME/rp_mech/knp_gm3 && ./pipe.sh 1 qwen3_8b $Q8 0.85 ) &
( ab 2 gemma3_12b $GJ; cd $HOME/rp_mech/knp_gm3 && ./pipe.sh 2 llama31_8b $LL 0.85; ./pipe.sh 2 gemma3_12b $GJ 0.85 ) &
( ab 3 mistral24b $MS; cd $HOME/rp_mech/knp_gm3 && ./pipe.sh 3 mistral24b $MS 0.85 ) &
wait; echo done > $D/runs/ALL_DONE
