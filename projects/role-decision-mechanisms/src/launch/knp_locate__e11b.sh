#!/bin/bash
# E11b: Qwen3-32B judges the located sentences of each 8-12B decision model; decision models then decide on the
# 32B-filtered stories (plus an oracle-judge variant). Local fvcrc20 GPU3.
PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; D=$HOME/rp_mech/knp_locate; H=$HOME/.cache/huggingface/hub; L=$HOME/rp_mech/lifechoice
J=$H/models--Qwen--Qwen3-32B/snapshots/$(ls $H/models--Qwen--Qwen3-32B/snapshots | head -1)
export CUDA_VISIBLE_DEVICES=3 GPU_UTIL=0.9 MAXLEN=4096
set -e
$PY - <<'P'
import json, os
D = os.path.expanduser("~/rp_mech/knp_locate")
with open(f"{D}/k_all.jsonl", "w") as fo:
    for t in ("qwen3_8b", "llama31_8b", "gemma3_12b"):
        for l in open(f"{D}/k_{t}.jsonl"):
            o = json.loads(l); o["id"] = f"{t}#{o['id']}"; fo.write(json.dumps(o) + "\n")
P
cd $L && $PY score_abcd.py $J qwen3_32b $D/k_all.jsonl $D/runs/k_all_by32.jsonl > $D/runs/k_all_by32.log 2>&1
$PY - <<'P'
import json, os
D = os.path.expanduser("~/rp_mech/knp_locate")
outs = {t: open(f"{D}/runs/k_{t}_by32.jsonl", "w") for t in ("qwen3_8b", "llama31_8b", "gemma3_12b")}
for l in open(f"{D}/runs/k_all_by32.jsonl"):
    o = json.loads(l); t, i = o["id"].split("#", 1); o["id"] = i; outs[t].write(json.dumps(o) + "\n")
P
for T in qwen3_8b llama31_8b gemma3_12b; do
  case $T in qwen3_8b) M=$H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218;;
             llama31_8b) M=$H/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77;;
             gemma3_12b) M=$H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80;; esac
  cd $S && KSUF=_by32 $PY -I build_knp_locate.py act $D $T > $D/runs/build_${T}_by32.log 2>&1
  cd $L && GPU_UTIL=0.85 $PY score_abcd.py $M $T $D/ab_${T}_by32.jsonl $D/runs/ab_${T}_by32.jsonl > $D/runs/ab_${T}_by32.log 2>&1
done
echo done > $D/runs/done_e11b
