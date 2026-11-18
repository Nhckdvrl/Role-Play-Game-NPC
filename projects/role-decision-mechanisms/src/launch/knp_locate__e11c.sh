#!/bin/bash
# E11c: judge variants (access wording; native thinking) by Qwen3-8B (GPU0) and Qwen3-32B (GPU3) on the E11-located
# sentences, then each decision model decides on the filtered stories.  Local fvcrc20.
PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/knp_locate; H=$HOME/.cache/huggingface/hub; L=$HOME/rp_mech/lifechoice
Q8=$H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218; Q32=$H/models--Qwen--Qwen3-32B/snapshots/9216db5781bf21249d130ec9da846c4624c16137
TAGS="qwen3_8b llama31_8b gemma3_12b"
cd $S
(CUDA_VISIBLE_DEVICES=0 $PY judge_variants.py access $Q8 qwen3_8b _acc8 $TAGS > $D/runs/jv_acc8.log 2>&1
 CUDA_VISIBLE_DEVICES=0 $PY judge_variants.py think $Q8 qwen3_8b _th8 $TAGS > $D/runs/jv_th8.log 2>&1) &
(CUDA_VISIBLE_DEVICES=3 GPU_UTIL=0.9 $PY judge_variants.py access $Q32 qwen3_32b _acc32 $TAGS > $D/runs/jv_acc32.log 2>&1
 CUDA_VISIBLE_DEVICES=3 GPU_UTIL=0.9 $PY judge_variants.py think $Q32 qwen3_32b _th32 $TAGS > $D/runs/jv_th32.log 2>&1) &
wait
for T in $TAGS; do
  case $T in qwen3_8b) M=$Q8;; llama31_8b) M=$H/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77;;
             gemma3_12b) M=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80;; esac
  for SUF in _acc8 _th8 _acc32 _th32; do
    [ -f $D/runs/k_${T}${SUF}.jsonl ] || continue
    cd $S && KSUF=$SUF $PY -I build_knp_locate.py act $D $T > $D/runs/build_${T}${SUF}.log 2>&1
  done
  python3 - "$T" <<'P'
import json, os, sys
D = os.path.expanduser("~/rp_mech/knp_locate"); T = sys.argv[1]
with open(f"{D}/ab_{T}_jv.jsonl", "w") as fo:
    for suf in ("_acc8", "_th8", "_acc32", "_th32"):
        p = f"{D}/ab_{T}{suf}.jsonl"
        if os.path.exists(p):
            for l in open(p):
                o = json.loads(l); o["id"] = f"{suf}#{o['id']}"; fo.write(json.dumps(o) + "\n")
P
  cd $L && CUDA_VISIBLE_DEVICES=0 GPU_UTIL=0.85 MAXLEN=4096 $PY score_abcd.py $M $T $D/ab_${T}_jv.jsonl $D/runs/ab_${T}_jv.jsonl > $D/runs/ab_${T}_jv.log 2>&1
  python3 - "$T" <<'P'
import json, os, sys
D = os.path.expanduser("~/rp_mech/knp_locate"); T = sys.argv[1]
outs = {}
for l in open(f"{D}/runs/ab_{T}_jv.jsonl"):
    o = json.loads(l); suf, i = o["id"].split("#", 1); o["id"] = i
    if suf not in outs: outs[suf] = open(f"{D}/runs/ab_{T}{suf}.jsonl", "w")
    outs[suf].write(json.dumps(o) + "\n")
P
done
echo done > $D/runs/done_e11c
