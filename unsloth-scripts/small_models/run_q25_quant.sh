#!/bin/bash
# Qwen2.5-1.5B standalone summary/risk quants on the training machine, built like the small-model quants
# (Ollama 0.19, SYSTEM + num_predict in the Modelfile), from both merges:
#   standard  = existing unsloth merged_16bit (what the published models were built from)
#   dq        = merge_dequant.py (adapter merged into the dequantized 4-bit base)
# then inference with the same scripts/arguments as the small-model quants.
# Usage: nohup ~/b11_eval/run_q25_quant.sh > ~/b11_eval/q25/run.log 2>&1 &
export PATH=~/ollama019/bin:$PATH
PY=~/venvs/unsloth/bin/python
U=~/slips-tools/unsloth-scripts
W=~/b11_eval/q25
mkdir -p $W/gguf $W/results
log() { echo "$(date '+%F %T') $*" | tee -a $W/status.txt; }

ollama serve > $W/ollama.log 2>&1 &
OLLAMA=$!
sleep 10

# task:adapter:merged16:num_predict
for spec in summary:qwen_finetuned_4096_20gb:qwen_finetuned_4096_20gb_merged_16bit:1024 \
            risk:qwen_risk_finetuned:qwen_risk_finetuned_merged_16bit:512; do
  IFS=: read T ADAPTER MERGED NP <<< "$spec"
  log "START $T"
  rm -rf $W/gguf/qwen2.5_1.5b_${T}_std $W/gguf/qwen2.5_1.5b_${T}_dq
  ln -s $U/$MERGED $W/gguf/qwen2.5_1.5b_${T}_std
  (cd $U && $PY ~/b11_eval/merge_dequant.py $ADAPTER unsloth/Qwen2.5-1.5B-Instruct $W/gguf/qwen2.5_1.5b_${T}_dq) > $W/merge_$T.log 2>&1 \
    || { log "merge failed $T"; continue; }
  log "merged $T"
  $W/quantize.sh --model-dir $W/gguf/qwen2.5_1.5b_${T}_std --name stratosphere/qwen2.5-1.5b-slips-immune-${T}-std --num-predict $NP > $W/quant_${T}_std.log 2>&1
  log "quant std $T rc=$?"
  $W/quantize.sh --model-dir $W/gguf/qwen2.5_1.5b_${T}_dq --name stratosphere/qwen2.5-1.5b-slips-immune-${T}-dq --num-predict $NP > $W/quant_${T}_dq.log 2>&1
  log "quant dq $T rc=$?"
done
ollama list | tee -a $W/status.txt

cd $U
for m in std dq; do
  for q in q4_k_m q5_k_m q8_0; do
    $PY run_finetuned_inference.py --input ~/b11_eval/standalone_summary_eval_input.json --output $W/results/summary_qwen2.5-1.5b-${m}_$q.json \
      --url http://localhost:11434/v1 --model-name stratosphere/qwen2.5-1.5b-slips-immune-summary-${m}:$q \
      --prompt-format merged --max-completion-tokens 1024 --max-input-tokens 4096 > $W/results/summary_qwen2.5-1.5b-${m}_$q.log 2>&1
    log "summary $m $q rc=$?"
    $PY run_finetuned_inference_risk.py --input ~/b11_eval/standalone_risk_eval_input.json --output $W/results/risk_qwen2.5-1.5b-${m}_$q.json \
      --url http://localhost:11434/v1 --model-name stratosphere/qwen2.5-1.5b-slips-immune-risk-${m}:$q \
      --max-completion-tokens 512 --max-input-tokens 4096 > $W/results/risk_qwen2.5-1.5b-${m}_$q.log 2>&1
    log "risk $m $q rc=$?"
  done
done
kill $OLLAMA
log ALL_DONE
