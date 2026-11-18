#!/bin/bash
# E23: judge saw/never stories (thinking Qwen3-32B, 4 shards on local GPUs) -> build -> score 4 families (A/B).
PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/knp_locate; H=$HOME/.cache/huggingface/hub; L=$HOME/rp_mech/lifechoice
Q32=$H/models--Qwen--Qwen3-32B/snapshots/9216db5781bf21249d130ec9da846c4624c16137
cd $S
for s in 0 1 2 3; do CUDA_VISIBLE_DEVICES=$s GPU_UTIL=0.92 $PY build_knp_allsent2.py judge $s 4 $Q32 > $D/runs/e23_judge_$s.log 2>&1 & done
wait
for s in 0 1 2 3; do [ -f $D/runs/ksent2_by32_$s.jsonl ] || { echo "missing shard $s"; exit 1; }; done
$PY -I build_knp_allsent2.py build > $D/runs/e23_build.log 2>&1 || exit 1
run() { cd $L && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=4096 $PY score_abcd.py $3 $2 $D/ab_access2.jsonl $D/runs/ab_access2_$2.jsonl > $D/runs/ab_access2_$2.log 2>&1; }
run 0 qwen3_8b $H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218 0.85 &
run 1 llama31_8b $H/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77 0.85 &
run 2 gemma3_12b $H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80 0.85 &
run 3 mistral24b $H/models--mistralai--Mistral-Small-24B-Instruct-2501/snapshots/9527884be6e5616bdd54de542f9ae13384489724 0.9 &
wait; echo done > $D/runs/done_e23
