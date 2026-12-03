#!/usr/bin/env bash
# Quantize a merged 16-bit model to GGUF and register it with the local Ollama (small models).
#
# Parameterized copy of publish_to_ollama_unified.sh: the model directory and the Ollama
# name are arguments, the Modelfile sets num_ctx, and nothing is pushed unless --push is given.
#
# Prerequisites:
#   - venv in unsloth-scripts (for llama.cpp convert_hf_to_gguf.py)
#   - llama.cpp in ~/.unsloth/llama.cpp (convert_hf_to_gguf.py, llama-quantize)
#   - `ollama login` only when using --push
#
# Usage:
#   ./quantize_to_ollama_small.sh --model-dir DIR --name OLLAMA_NAME [--quant quant] [--num-ctx N] [--push]
#
#   --model-dir  Merged 16-bit HF model directory
#   --name       Ollama model name, e.g. stratosphere/qwen3-0.6b-slips-immune-risk
#   --quant      One of: q4_k_m, q5_k_m, q8_0  (default: all three)
#   --num-ctx    Context window set in the Modelfile (default: 8192 = 4096 input + completion)
#   --num-predict  Max tokens generated, set in the Modelfile. Ollama's OpenAI endpoint ignores
#                the max_completion_tokens sent by run_finetuned_inference*.py, so without
#                this the generation is uncapped (use 1024 for summary, 512 for risk)
#   --no-mtp     Drop the Qwen3.5 multi-token-prediction head (Ollama 0.19 can't load it;
#                it is only used for speculative decoding and is not fine-tuned)
#   --push       Also tag latest (= first quant) and push to ollama.com
#
# Examples:
#   ./quantize_to_ollama_small.sh --model-dir gguf_b11/qwen3_0.6b_risk_finetuned_merged_16bit \
#       --name stratosphere/qwen3-0.6b-slips-immune-risk

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MODEL_PATH=""
OLLAMA_NAME=""
QUANT_ARG=""
NUM_CTX=8192
PUSH=0
CONVERT_ARGS=()
NUM_PREDICT=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --model-dir) MODEL_PATH="$(cd "$2" && pwd)"; shift 2 ;;
        --name) OLLAMA_NAME="$2"; shift 2 ;;
        --quant) QUANT_ARG="$2"; shift 2 ;;
        --num-ctx) NUM_CTX="$2"; shift 2 ;;
        --num-predict) NUM_PREDICT="$2"; shift 2 ;;
        --no-mtp) CONVERT_ARGS+=(--no-mtp); shift ;;
        --push) PUSH=1; shift ;;
        *) echo "Unknown argument: $1"; exit 1 ;;
    esac
done

if [[ -z "$MODEL_PATH" || -z "$OLLAMA_NAME" ]]; then
    echo "--model-dir and --name are required"; exit 1
fi

DEFAULT_QUANTS=(q4_k_m q5_k_m q8_0)

if [[ -n "$QUANT_ARG" ]]; then
    QUANTS=("${QUANT_ARG,,}")
else
    QUANTS=("${DEFAULT_QUANTS[@]}")
fi

source /home/jovyan/venvs/unsloth/bin/activate

# GGUF files go next to the model: <model-dir>/../gguf_<model-dir name>/
GGUF_ROOT="$(dirname "${MODEL_PATH}")/gguf_$(basename "${MODEL_PATH}")"

echo "Model path:  ${MODEL_PATH}"
echo "Ollama name: ${OLLAMA_NAME}"
echo "Quants:      ${QUANTS[*]}"
echo "num_ctx:     ${NUM_CTX}"
echo "num_predict: ${NUM_PREDICT:-unset}"
echo "GGUF dir:    ${GGUF_ROOT}"
echo

LLAMA_CPP_DIR="/home/jovyan/.unsloth/llama.cpp"
CONVERT_SCRIPT="${LLAMA_CPP_DIR}/convert_hf_to_gguf.py"
LLAMA_QUANTIZE="${LLAMA_CPP_DIR}/llama-quantize"

declare -A QUANT_NAME_MAP
QUANT_NAME_MAP[q4_k_m]="Q4_K_M"
QUANT_NAME_MAP[q5_k_m]="Q5_K_M"
QUANT_NAME_MAP[q8_0]="Q8_0"

# 1. Convert HF model to F16 GGUF once
mkdir -p "${GGUF_ROOT}"
F16_GGUF="${GGUF_ROOT}/model-f16.gguf"
if [[ ! -f "${F16_GGUF}" ]]; then
    echo "==> Converting HF model to F16 GGUF..."
    python3 "${CONVERT_SCRIPT}" "${MODEL_PATH}" --outtype f16 --outfile "${F16_GGUF}" "${CONVERT_ARGS[@]}"
else
    echo "==> F16 GGUF already exists, skipping conversion."
fi

TAGS_BUILT=()

for QUANT in "${QUANTS[@]}"; do
    OUT_DIR="${GGUF_ROOT}/${QUANT}"
    TAG="${OLLAMA_NAME}:${QUANT}"
    QUANT_UPPER="${QUANT_NAME_MAP[$QUANT]}"
    QUANT_GGUF="${OUT_DIR}/model-${QUANT_UPPER}.gguf"

    mkdir -p "${OUT_DIR}"

    # 2. Quantize
    echo "==> Quantizing to ${QUANT_UPPER}..."
    "${LLAMA_QUANTIZE}" "${F16_GGUF}" "${QUANT_GGUF}" "${QUANT_UPPER}"

    # 3. Write Modelfile (plain ChatML, as used in training; no thinking block).
    #    SYSTEM reproduces the qwen-2.5 chat template used in training and by serve_model.py:
    #    it adds this default system prompt when the request has no system message
    #    (the risk training records are user-only, so the models were trained with it).
    cat > "${OUT_DIR}/Modelfile" <<EOF
FROM ./model-${QUANT_UPPER}.gguf

SYSTEM """You are Qwen, created by Alibaba Cloud. You are a helpful assistant."""

TEMPLATE """{{ if .System }}<|im_start|>system
{{ .System }}<|im_end|>
{{ end }}<|im_start|>user
{{ .Prompt }}<|im_end|>
<|im_start|>assistant
{{ .Response }}<|im_end|>
"""

PARAMETER stop "<|im_end|>"
PARAMETER stop "<|endoftext|>"
PARAMETER num_ctx ${NUM_CTX}
EOF
    if [[ -n "$NUM_PREDICT" ]]; then
        echo "PARAMETER num_predict ${NUM_PREDICT}" >> "${OUT_DIR}/Modelfile"
    fi

    # 4. Register locally with Ollama
    echo "==> Creating Ollama model: ${TAG}"
    (cd "$OUT_DIR" && ollama create "$TAG" -f Modelfile)

    TAGS_BUILT+=("$TAG")
done

if [[ "$PUSH" -eq 1 ]]; then
    # Tag latest = first quant built (q4_k_m by default)
    LATEST_SOURCE="${OLLAMA_NAME}:${QUANTS[0]}"
    echo "==> Tagging ${QUANTS[0]} as latest..."
    ollama cp "$LATEST_SOURCE" "${OLLAMA_NAME}:latest"

    for TAG in "${TAGS_BUILT[@]}" "${OLLAMA_NAME}:latest"; do
        echo "==> Pushing ${TAG}..."
        ollama push "$TAG"
    done
fi

echo
echo "Done. Built ${TAGS_BUILT[*]}$([[ "$PUSH" -eq 1 ]] && echo " (pushed)" || echo " (local only)")"
