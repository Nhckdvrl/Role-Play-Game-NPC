#!/bin/bash
D=$HOME/rp_mech/knp_locate; H=$HOME/.cache/huggingface/hub
GPU_UTIL=0.7 $D/pipe.sh 0 qwen3_8b $H/models--Qwen--Qwen3-8B/snapshots/b968826d9c46dd6066d109eabc6255188de91218 &
GPU_UTIL=0.7 $D/pipe.sh 1 llama31_8b $H/models--NousResearch--Meta-Llama-3.1-8B-Instruct/snapshots/d10aef7999a2b5ba950ab3974312feeedbfe0b77 &
GPU_UTIL=0.85 $D/pipe.sh 2 gemma3_12b $H/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80 &
wait
