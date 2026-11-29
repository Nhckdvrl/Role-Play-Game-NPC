#!/bin/bash
# Freeze 2 work-queue worker: claims one checkpoint at a time (atomic mkdir lock on NFS), re-merges missing weights, scores all its
# test sets with ONE model load (score_multi.py).  usage: f2worker.sh GPU   (run on any node sharing $HOME)
G=$1
P=$HOME/miniconda3/envs/vllm/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/traincog
R=$HOME/rp_mech/freeze2/runs; L=$HOME/rp_mech/freeze2/locks; mkdir -p $R $L
Q=Qwen--Qwen3-8B; GM=google--gemma-3-12b-it
F1=$HOME/rp_mech/freeze1_m2.jsonl; F2=$HOME/rp_mech/freeze1_m3.jsonl; F7=$HOME/rp_mech/freeze2/diag7.jsonl
FK=$HOME/rp_mech/method/knp_test/prompts.jsonl; FB=$HOME/rp_mech/method/test/base.jsonl; FF=$HOME/rp_mech/method/test/flip.jsonl
# job = TAG:MERGED(or BASE):REPO ; seeds needing a re-merge first
JOBS="qwen3_8b_tc_action_qwen3_8b_s2:action_qwen3_8b_s2:$Q qwen3_8b_tc_action_qwen3_8b_s3:action_qwen3_8b_s3:$Q qwen3_8b_tc_construct_qwen3_8b_s3:construct_qwen3_8b_s3:$Q
qwen3_8b:BASE:$Q gemma3_12b:BASE:$GM qwen3_8b_tc_final:final:$Q qwen3_8b_tc_final_s2:final_s2:$Q gemma3_12b_tc_final:final_gemma3_12b:$GM
qwen3_8b_tc_gmixgold:gmixgold:$Q gemma3_12b_tc_gmixgold:gmixgold_gemma3_12b:$GM qwen3_8b_tc_action:action:$Q gemma3_12b_tc_action:action_gemma3_12b:$GM
qwen3_8b_tc_construct:construct:$Q qwen3_8b_tc_construct_qwen3_8b_s2:construct_qwen3_8b_s2:$Q gemma3_12b_tc_construct:construct_gemma3_12b:$GM
qwen3_8b_tc_wrapdiv:wrapdiv:$Q gemma3_12b_tc_wrapdiv:wrapdiv_gemma3_12b:$GM qwen3_8b_tc_wrap3:wrap3:$Q qwen3_8b_tc_mvgold:mvgold:$Q gemma3_12b_tc_mvgold:mvgold_gemma3_12b:$GM"
for J in $JOBS; do
  T=${J%%:*}; rest=${J#*:}; N=${rest%%:*}; REPO=${rest#*:}
  mkdir $L/$T 2>/dev/null || continue          # claimed by another worker
  B=$(ls -d $HOME/.cache/huggingface/hub/models--$REPO/snapshots/*/ | head -1)
  if [ "$N" = "BASE" ]; then MP=$B; PAIRS="$F7:$R/diag7_$T.jsonl $FK:$R/knp_$T.jsonl"; else
    MP=$D/merged_$N
    if ! ls $MP/*.safetensors >/dev/null 2>&1; then cd $S; env CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G $P train_cog.py merge $B $D/run_$N $MP > $R/merge_$N.log 2>&1; fi
    for f in added_tokens.json chat_template.json preprocessor_config.json processor_config.json special_tokens_map.json tokenizer.model; do [ -f $B/$f ] && cp -n $B/$f $MP/; done
    PAIRS="$F7:$R/diag7_$T.jsonl $FK:$R/knp_$T.jsonl $F1:$R/m2_$T.jsonl $F2:$R/m3_$T.jsonl $FB:$R/mvbase_$T.jsonl $FF:$R/mvflip_$T.jsonl"
  fi
  case $REPO in $Q) BT=qwen3_8b;; *) BT=gemma3_12b;; esac
  [ -f $HOME/rp_mech/lifechoice/prefill_$T.txt ] || cp $HOME/rp_mech/lifechoice/prefill_$BT.txt $HOME/rp_mech/lifechoice/prefill_$T.txt
  cd $HOME/rp_mech/lifechoice
  env CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G VLLM_USE_FLASHINFER_SAMPLER=0 GPU_UTIL=0.85 MAXLEN=4096 \
    $P score_multi.py $MP $T $PAIRS > $R/multi_$T.log 2>&1 && touch $L/$T/done
done
echo done > $R/worker_$(hostname)_$G.done
