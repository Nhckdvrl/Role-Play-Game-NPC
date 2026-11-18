#!/bin/bash
# E22c: exhaustive thinking-32B judging of every sentence -> filtered stories -> dialogue + A/B for four families.
PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/knp_locate; H=$HOME/.cache/huggingface/hub; L=$HOME/rp_mech/lifechoice
Q32=$H/models--Qwen--Qwen3-32B/snapshots/9216db5781bf21249d130ec9da846c4624c16137
cd $S && CUDA_VISIBLE_DEVICES=3 GPU_UTIL=0.9 $PY build_knp_allsent.py judge $D $Q32 > $D/runs/ksent.log 2>&1 || exit 1
cd $S && $PY -I build_knp_allsent.py build $D >> $D/runs/ksent.log 2>&1
cp $D/free_allsent_th32.jsonl $D/free_allsent_th32.jsonl.bak
run() { # gpu tag model util
  cd $L && CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=$4 MAXLEN=4096 $PY score_abcd.py $3 $2 $D/ab_allsent.jsonl $D/runs/ab_allsent_$2.jsonl > $D/runs/ab_allsent_$2.log 2>&1
  cd $HOME/rp_mech/knp_dialog && sed -e "s#FILTERED=\${2%_f}_th32#FILTERED=allsent_th32#" pipe_f.sh > pipe_a.sh && chmod +x pipe_a.sh && ./pipe_a.sh $1 ${2}_a $3 $4; }
run 0 qwen3_8b $H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218 0.85 &
run 1 llama31_8b $H/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77 0.85 &
run 2 gemma3_12b $H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80 0.85 &
run 3 mistral24b $H/models--mistralai--Mistral-Small-24B-Instruct-2501/snapshots/9527884be6e5616bdd54de542f9ae13384489724 0.9 &
wait; echo done > $D/runs/done_e22c
