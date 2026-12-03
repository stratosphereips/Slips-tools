#!/bin/bash
# Raspberry Pi 5 llama.cpp speed test of the B11 dq models (task B11, plan step 6).
#
# Compares the runtime against the Ollama benchmark (bench_ollama.py) on the same GGUF files:
# llama-bench measures prompt processing (pp, the time to first token) and generation (tg)
# with synthetic tokens at the sizes of a median incident (~2048 in, 256 out), 4 threads,
# 3 repetitions. Speed depends only on architecture and quant, so the summary GGUF of each
# base/quant stands for both tasks (the risk GGUF has the same shape).
#
# Builds llama.cpp into ~/llama.cpp on first run. Results: llamacpp_bench.jsonl (llama-bench
# jsonl, one line per test) plus the SoC temperature/throttling before and after each model.
#
# Usage (on the Pi): bash bench_llamacpp.sh [--cooldown 60] [--pp 2048] [--tg 256] [--reps 3]
set -e
COOLDOWN=60; PP=2048; TG=256; REPS=3
while [ $# -gt 0 ]; do
  case $1 in
    --cooldown) COOLDOWN=$2; shift 2 ;; --pp) PP=$2; shift 2 ;;
    --tg) TG=$2; shift 2 ;; --reps) REPS=$2; shift 2 ;; *) echo "unknown $1"; exit 1 ;;
  esac
done
LLAMA=~/llama.cpp
MODELS=~/b11_models
OUT=~/rpi_bench/llamacpp_bench.jsonl

if [ ! -x $LLAMA/build/bin/llama-bench ]; then
  [ -d $LLAMA ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp $LLAMA
  cmake -S $LLAMA -B $LLAMA/build -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF
  cmake --build $LLAMA/build --target llama-bench -j 4
fi
echo "llama.cpp $(git -C $LLAMA rev-parse --short HEAD)"

# free the CPU and RAM: nothing else may run during the test
curl -s localhost:11434/api/ps | grep -q '"name"' && { echo "an Ollama model is loaded, stop it first"; exit 1; }

soc() { echo "$(vcgencmd measure_temp | cut -d= -f2) $(vcgencmd get_throttled | cut -d= -f2)"; }

for quant in q4_k_m q5_k_m q8_0; do
  for base in qwen3.5_0.8b qwen3_0.6b qwen2.5_1.5b; do
    gguf=$(ls $MODELS/gguf_${base}_summary_*/$quant/*.gguf)
    sleep $COOLDOWN
    before=$(soc)
    $LLAMA/build/bin/llama-bench -m $gguf -p $PP -n $TG -t 4 -r $REPS -o jsonl >> $OUT
    echo "$(date +%T) $base $quant done, SoC before: $before, after: $(soc)"
  done
done
echo LLAMACPP_DONE
