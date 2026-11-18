#!/bin/bash
# E11d: end-to-end with the thinking 32B judge: free generation on th32-filtered stories (Qwen/Llama/Gemma, GPU0),
# and Mistral: th32 judge -> act -> A/B -> free generation (GPU3). Judges: Qwen3-8B, Gemma-12B. Local fvcrc20.
PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/knp_locate; H=$HOME/.cache/huggingface/hub; L=$HOME/rp_mech/lifechoice
Q8=$H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218; Q32=$H/models--Qwen--Qwen3-32B/snapshots/9216db5781bf21249d130ec9da846c4624c16137
LL=$H/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77; GM=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80
MS=$H/models--mistralai--Mistral-Small-24B-Instruct-2501/snapshots/9527884be6e5616bdd54de542f9ae13384489724
judge() { cd $L; for J in qwen3_8b gemma3_12b; do JM=$Q8; [ $J = gemma3_12b ] && JM=$GM
  CUDA_VISIBLE_DEVICES=$1 GPU_UTIL=0.85 MAXLEN=4096 PREFILL="Answer: **" $PY score_abcd.py $JM $J $D/judge_in_$2.jsonl $D/runs/judge_$2_by_$J.jsonl > $D/runs/judge_$2_by_$J.log 2>&1; done; }
(for T in qwen3_8b llama31_8b gemma3_12b; do M=$Q8; [ $T = llama31_8b ] && M=$LL; [ $T = gemma3_12b ] && M=$GM
   cd $S && CUDA_VISIBLE_DEVICES=0 GPU_UTIL=0.85 $PY -I gen_knp_rewrite.py gen $M ${T}_th32 $D > $D/runs/gen_${T}_th32.log 2>&1
   judge 0 ${T}_th32; done) &
(cd $S && CUDA_VISIBLE_DEVICES=3 GPU_UTIL=0.9 $PY judge_variants.py think $Q32 qwen3_32b _th32 mistral24b > $D/runs/jv_th32_mistral.log 2>&1
 cd $S && KSUF=_th32 $PY -I build_knp_locate.py act $D mistral24b > $D/runs/build_mistral24b_th32.log 2>&1
 cd $L && CUDA_VISIBLE_DEVICES=3 GPU_UTIL=0.9 MAXLEN=4096 $PY score_abcd.py $MS mistral24b $D/ab_mistral24b_th32.jsonl $D/runs/ab_mistral24b_th32.jsonl > $D/runs/ab_mistral24b_th32.log 2>&1
 cd $S && CUDA_VISIBLE_DEVICES=3 GPU_UTIL=0.9 $PY -I gen_knp_rewrite.py gen $MS mistral24b_th32 $D > $D/runs/gen_mistral24b_th32.log 2>&1
 judge 3 mistral24b_th32) &
wait; echo done > $D/runs/done_e11d
