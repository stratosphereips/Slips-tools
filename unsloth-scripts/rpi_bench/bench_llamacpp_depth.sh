#!/bin/bash
# Generation speed vs context depth on the Pi 5 (task B11, plan step 6).
# llama-bench tg128 after 0 and 2048 tokens of context (-d), comparing the default
# attention path (-fa 0, f16 KV cache) with flash attention and an 8-bit KV cache.
# q4_k_m summary GGUF of each base model; output llamacpp_depth.jsonl.
# Usage (on the Pi): bash bench_llamacpp_depth.sh
LLAMA=~/llama.cpp/build/bin/llama-bench
OUT=~/rpi_bench/llamacpp_depth.jsonl
for base in qwen3.5_0.8b qwen3_0.6b qwen2.5_1.5b; do
  gguf=$(ls ~/b11_models/gguf_${base}_summary_*/q4_k_m/*.gguf)
  sleep 60
  $LLAMA -m $gguf -p 0 -n 128 -d 0,2048 -t 4 -r 2 -fa 0 -o jsonl >> $OUT
  $LLAMA -m $gguf -p 0 -n 128 -d 0,2048 -t 4 -r 2 -fa 1 -ctk f16,q8_0 -ctv f16,q8_0 -o jsonl >> $OUT
  echo "$(date +%T) $base done, $(vcgencmd measure_temp) $(vcgencmd get_throttled)"
done
echo DEPTH_DONE
