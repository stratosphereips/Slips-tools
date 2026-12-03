#!/bin/bash
# Small-model inference: serve each model in NF4 (as the Qwen2.5 baseline) and run the baseline inference scripts.
# Usage: nohup ~/b11_eval/run_inference.sh > ~/b11_eval/run.log 2>&1 &
cd ~/slips-tools/unsloth-scripts
PY=~/venvs/unsloth/bin/python
OUT=~/b11_eval/results
mkdir -p $OUT
NOTHINK='{"enable_thinking": false}'

log() { echo "$(date '+%F %T') $*" | tee -a ~/b11_eval/status.txt; }

serve() {  # model, extra kwargs json
  $PY serve_model_small.py "$1" --model-alias finetuned --device cuda --quant 4bit --chat-template-kwargs "$2" > ~/b11_eval/server_$(basename $1).log 2>&1 &
  SERVER=$!
  for i in $(seq 1 120); do
    curl -sf http://localhost:8000/v1/models > /dev/null && return 0
    kill -0 $SERVER 2>/dev/null || { log "server died: $1"; return 1; }
    sleep 5
  done
  log "server timeout: $1"; return 1
}
stop() { kill $SERVER; wait $SERVER 2>/dev/null; sleep 5; }

summary() {  # tag
  $PY run_finetuned_inference.py --input ~/b11_eval/standalone_summary_eval_input.json --output $OUT/summary_$1.json \
    --url http://localhost:8000/v1 --model-name finetuned --prompt-format merged \
    --max-completion-tokens 1024 --max-input-tokens 4096 > ~/b11_eval/infer_summary_$1.log 2>&1
  log "summary $1 rc=$?"
}
risk() {  # tag
  $PY run_finetuned_inference_risk.py --input ~/b11_eval/standalone_risk_eval_input.json --output $OUT/risk_$1.json \
    --url http://localhost:8000/v1 --model-name finetuned \
    --max-completion-tokens 512 --max-input-tokens 4096 > ~/b11_eval/infer_risk_$1.log 2>&1
  log "risk $1 rc=$?"
}

run() {  # model, tag, tasks, kwargs
  log "START $2 ($1)"
  serve "$1" "$4" || return
  for t in $3; do $t $2; done
  stop
  log "END $2"
}

run qwen3_0.6b_summary_finetuned_merged_16bit   qwen3_0.6b_ft   summary      '{}'
run qwen3_0.6b_risk_finetuned_merged_16bit      qwen3_0.6b_ft   risk         '{}'
run qwen3.5_0.8b_summary_finetuned_merged_16bit qwen3.5_0.8b_ft summary      '{}'
run qwen3.5_0.8b_risk_finetuned_merged_16bit    qwen3.5_0.8b_ft risk         '{}'
run unsloth/Qwen3-0.6B                          qwen3_0.6b_base "summary risk" "$NOTHINK"
run unsloth/Qwen3.5-0.8B                        qwen3.5_0.8b_base "summary risk" "$NOTHINK"
log ALL_DONE
