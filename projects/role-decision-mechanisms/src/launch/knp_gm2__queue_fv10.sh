#!/bin/bash
# fvcrc10: after the E25 gemma judges free GPU0/GPU3, run E26 for gemma3_12b (GPU0) and mistral24b (GPU3)
D=$HOME/rp_mech/knp_gm; cd $HOME/rp_mech/knp_gm2
( until [ -f $D/runs/done_gemma_qwen3_8b ]; do sleep 60; done; ./pipe.sh 0 gemma3_12b /home/xiang/.cache/huggingface/hub/models--google--gemma-3-12b-it/snapshots/96b6f1eccf38110c56df3a15bffe176da04bfd80 0.5 ) &
( until [ -f $D/runs/done_gemma_gemma3_12b ]; do sleep 60; done; ./pipe.sh 3 mistral24b /home/xiang/.cache/huggingface/hub/models--mistralai--Mistral-Small-24B-Instruct-2501/snapshots/9527884be6e5616bdd54de542f9ae13384489724 0.68 ) &
wait
