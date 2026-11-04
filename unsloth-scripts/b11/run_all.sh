#!/bin/bash
# B11: train standalone summary + risk models, Qwen3-0.6B first, then Qwen3.5-0.8B
source ~/venvs/unsloth/bin/activate
cd ~/slips-tools/unsloth-scripts
for cfg in config_summary_qwen3-0.6b config_risk_qwen3-0.6b config_summary_qwen3.5-0.8b config_risk_qwen3.5-0.8b; do
    echo "$(date "+%F %T") START $cfg" >> ~/b11_runs/status.txt
    python train_small.py --config $cfg.yaml > ~/b11_runs/$cfg.log 2>&1
    rc=$?
    echo "$(date "+%F %T") END   $cfg rc=$rc" >> ~/b11_runs/status.txt
done
echo "$(date "+%F %T") ALL_DONE" >> ~/b11_runs/status.txt
