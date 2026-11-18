#!/bin/bash
# E12: E11 pipeline (plain leak, own-K locate-then-judge, free generation) across Qwen3 scale; E13: Qwen3-8B thinking on KNP.
D=$HOME/rp_mech/knp_locate; PY=$HOME/miniconda3/envs/verl-clean/bin/python; S=$HOME/Role-Play-Game-NPC/projects/role-decision-mechanisms/src
GPU_UTIL=0.85 $D/pipe.sh 0 qwen3_4b /home/xiang/.cache/huggingface/hub/models--Qwen--Qwen3-4B/snapshots/1cfa9a7208912126459214e8b04321603b3df60c &
GPU_UTIL=0.85 $D/pipe.sh 1 qwen3_14b /home/xiang/.cache/huggingface/hub/models--Qwen--Qwen3-14B/snapshots/40c069824f4251a91eefaf281ebe4c544efd3e18 &
GPU_UTIL=0.93 $D/pipe.sh 2 qwen3_32b /home/xiang/.cache/huggingface/hub/models--Qwen--Qwen3-32B/snapshots/9216db5781bf21249d130ec9da846c4624c16137 &
(cd $S && CUDA_VISIBLE_DEVICES=3 GPU_UTIL=0.88 $PY think_knp.py /home/xiang/.cache/huggingface/hub/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218 qwen3_8b $HOME/rp_mech/knp_think > $HOME/rp_mech/knp_think/think_qwen3_8b.log 2>&1; echo done > $HOME/rp_mech/knp_think/done_qwen3_8b) &
wait
