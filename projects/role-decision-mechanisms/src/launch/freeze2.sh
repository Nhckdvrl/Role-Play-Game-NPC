#!/bin/bash
# Freeze 2 test run (FREEZE2_PROTOCOL.md): every frozen checkpoint scored once on m2 / m3 / diag7 / KNP-test / MV test.
# usage: freeze2.sh GPU WAITFLAG TAG:MERGEDNAME[:REPO] ...   (MERGEDNAME = traincog/merged_<name>, or "BASE" for the untrained model;
#        missing merged weights are re-merged from run_<name>/lora.pt)
G=$1; W=$2; shift 2
P=$HOME/miniconda3/envs/vllm/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/traincog
R=$HOME/rp_mech/freeze2/runs; mkdir -p $R
while [ ! -f $W ]; do sleep 60; done
for X in "$@"; do
  T=$(echo $X | cut -d: -f1); N=$(echo $X | cut -d: -f2); REPO=$(echo $X | cut -d: -f3); REPO=${REPO:-Qwen--Qwen3-8B}
  B=$(ls -d $HOME/.cache/huggingface/hub/models--$REPO/snapshots/*/ | head -1)
  if [ "$N" = "BASE" ]; then MP=$B; SETS="diag7 knp"; else
    MP=$D/merged_$N; SETS="m2 m3 diag7 knp mvbase mvflip"
    if ! ls $MP/*.safetensors >/dev/null 2>&1; then cd $S; env CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G $P train_cog.py merge $B $D/run_$N $MP > $R/merge_$N.log 2>&1; fi
    for f in added_tokens.json chat_template.json preprocessor_config.json processor_config.json special_tokens_map.json tokenizer.model; do [ -f $B/$f ] && cp -n $B/$f $MP/; done
  fi
  [ -f $HOME/rp_mech/lifechoice/prefill_$T.txt ] || cp $HOME/rp_mech/lifechoice/prefill_$( [ "$REPO" = "Qwen--Qwen3-8B" ] && echo qwen3_8b || echo gemma3_12b ).txt $HOME/rp_mech/lifechoice/prefill_$T.txt
  cd $HOME/rp_mech/lifechoice
  for E in $SETS; do
    case $E in m2) F=$HOME/rp_mech/freeze1_m2.jsonl;; m3) F=$HOME/rp_mech/freeze1_m3.jsonl;; diag7) F=$HOME/rp_mech/freeze2/diag7.jsonl;;
      knp) F=$HOME/rp_mech/method/knp_test/prompts.jsonl;; mvbase) F=$HOME/rp_mech/method/test/base.jsonl;; mvflip) F=$HOME/rp_mech/method/test/flip.jsonl;; esac
    [ -s $R/${E}_$T.jsonl ] && continue
    env CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G VLLM_USE_FLASHINFER_SAMPLER=0 GPU_UTIL=0.85 MAXLEN=4096 \
      $P score_abcd_main.py $MP $T $F $R/${E}_$T.jsonl > $R/${E}_$T.log 2>&1
  done
done
echo done > $R/done_$G
