#!/bin/bash
# E28 after local E27b/E26-judge jobs finish
PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src; O=$HOME/rp_mech/knp_posmech
until [ -f $HOME/rp_mech/knp_label/runs/ALL_DONE ]; do sleep 60; done
cd $S
CUDA_VISIBLE_DEVICES=0 $PY mech_pos_knock.py /home/xiang/.cache/huggingface/hub/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218 qwen3_8b $O/qwen3_8b.jsonl 150 > $O/qwen3_8b.log 2>&1 &
CUDA_VISIBLE_DEVICES=1 $PY mech_pos_knock.py /home/xiang/.cache/huggingface/hub/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77 llama31_8b $O/llama31_8b.jsonl 150 > $O/llama31_8b.log 2>&1 &
CUDA_VISIBLE_DEVICES=2 $PY mech_pos_knock.py /home/xiang/.cache/huggingface/hub/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80 gemma3_12b $O/gemma3_12b.jsonl 150 > $O/gemma3_12b.log 2>&1 &
CUDA_VISIBLE_DEVICES=3 $PY mech_pos_knock.py /home/xiang/.cache/huggingface/hub/models--mistralai--Mistral-Small-24B-Instruct-2501/snapshots/9527884be6e5616bdd54de542f9ae13384489724 mistral24b $O/mistral24b.jsonl 150 > $O/mistral24b.log 2>&1 &
wait; echo done > $O/DONE
