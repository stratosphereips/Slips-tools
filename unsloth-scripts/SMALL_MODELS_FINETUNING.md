# Fine-Tuning Small Language Models for Slips (NLnet Task 37)

**Project:** Slips Immune I (NLnet 2024-04-415)  
**Task:** fine-tune very small language models (Qwen3-0.6B, Qwen3.5-0.8B) for the same security
analysis tasks as the Qwen2.5-1.5B models: incident summarization and cause/risk analysis.  
**Evaluation of these models:** [`MODEL_EVALUATION_REPORT.md`](MODEL_EVALUATION_REPORT.md) (NLnet task B10)

This document covers how the models were trained, merged, exported and published. Their quality
(LLM-judge scores, quantization, Raspberry Pi 5 benchmark) is reported separately in the evaluation report.

---

## Training — Standalone Summary and Risk Models

**Date:** 2026-10-26, 15:08–16:10  
**Machine:** `jupyter-catancar--nlnet.dyn.cloud.e-infra.cz` — NVIDIA A40 46 GB, venv `~/venvs/unsloth`
(torch 2.14.1+cu130, unsloth 2026.10.8, transformers 5.17.0, trl 1.15.0)  
**Script:** `train_small.py` (copy of `train_qwen.py`, chat format from config)  
**Runner:** `~/b11_runs/run_all.sh` (logs `~/b11_runs/<config>.log`)

### Setup

Everything identical to the Qwen2.5-1.5B baselines except the base model:

| | Summary | Risk |
|---|---|---|
| Baseline config | `config_summary_4096_20gb.yaml` | `config_risk_4096_20gb.yaml` |
| Training data | `train_dataset.json` (461) / `eval_dataset.json` (52) | `risk_combined_train_dataset.json` (1328) / `risk_combined_eval_dataset.json` (148) |
| Hyperparameters | LoRA r=64, alpha 64, RSLoRA, dropout 0, lr 2e-5 cosine, 3 epochs, effective batch 16, seq 4096, 4-bit QLoRA, bf16 | same |
| Chat format | `qwen-2.5` ChatML (no thinking tags), response-only loss | same |

Qwen3.5-0.8B additionally has LoRA on its linear-attention projections (`in_proj_qkv`,
`in_proj_z`, `out_proj`) so all 24 layers get attention adapters (18 of its layers use
linear attention). Its vision encoder is not trained.

### Configs and Outputs

All outputs in `~/slips-tools/unsloth-scripts/` on the training machine.

| Config | Base model | Adapter dir | Merged 16-bit dir |
|--------|-----------|-------------|-------------------|
| `config_summary_qwen3-0.6b.yaml` | `unsloth/Qwen3-0.6B` | `qwen3_0.6b_summary_finetuned` | `qwen3_0.6b_summary_finetuned_merged_16bit` (1.2 GB) |
| `config_risk_qwen3-0.6b.yaml` | `unsloth/Qwen3-0.6B` | `qwen3_0.6b_risk_finetuned` | `qwen3_0.6b_risk_finetuned_merged_16bit` (1.2 GB) |
| `config_summary_qwen3.5-0.8b.yaml` | `unsloth/Qwen3.5-0.8B` | `qwen3.5_0.8b_summary_finetuned` | `qwen3.5_0.8b_summary_finetuned_merged_16bit` (1.7 GB, incl. vision encoder) |
| `config_risk_qwen3.5-0.8b.yaml` | `unsloth/Qwen3.5-0.8B` | `qwen3.5_0.8b_risk_finetuned` | `qwen3.5_0.8b_risk_finetuned_merged_16bit` (1.7 GB, incl. vision encoder) |

### Results

| Model | Task | Trainable params | Records used (train / eval) | Steps | Time | Final train loss | Final eval loss |
|-------|------|------------------|-----------------------------|-------|------|------------------|-----------------|
| Qwen2.5-1.5B (baseline) | summary | — | ~301 / — | 57 | — | 0.217 | **0.196** |
| Qwen3-0.6B | summary | 40.4M | 301/461 / 34/52 | 57 | 7 min | 0.201 | 0.203 |
| Qwen3.5-0.8B | summary | 40.9M | 299/461 / 34/52 | 57 | 13 min | 0.194 | **0.178** |
| Qwen2.5-1.5B (baseline) | risk | — | ~912 / — | 171 | — | 1.057 | **1.198** |
| Qwen3-0.6B | risk | 40.4M | 912/1328 / 96/148 | 171 | 14 min | 1.123 | 1.270 |
| Qwen3.5-0.8B | risk | ~41M | 908/1328 / 96/148 | 171 | 28 min | 0.948 | **1.173** |

Baseline values read from `qwen_finetuned_4096_20gb` and `qwen_risk_finetuned`
`trainer_state.json` (the published standalone models).

### Observations

- **Like-for-like data.** The step counts equal the baselines (57 / 171): the same ~31–35%
  of records are dropped by the 4096-token cutoff for all models (see
  `TRAINING_TRUNCATION_ISSUE.md`). Qwen3 shares Qwen2.5's tokenizer, so it drops exactly the
  same records; Qwen3.5's tokenizer drops 2–4 more.
- **Qwen3-0.6B vs Qwen2.5-1.5B** (same tokenizer, so losses are directly comparable): slightly
  higher eval loss on both tasks (summary 0.203 vs 0.196, risk 1.270 vs 1.198) — a small gap
  for a model 2.5× smaller.
- **Qwen3.5-0.8B** has the lowest eval loss on both tasks (summary 0.178, risk 1.173). Its
  tokenizer is different (248k vs 152k vocabulary), so per-token losses are only indicative;
  the judge evaluation decides.
- Qwen3.5 trains ~2× slower than Qwen3 at similar size (its linear-attention layers don't use
  the optimized kernels).
- The merged Qwen3.5 models keep the vision encoder (~100M params), unchanged; text-only
  use is unaffected.

Evaluation of these models: [`MODEL_EVALUATION_REPORT.md`](MODEL_EVALUATION_REPORT.md).

---

## Export — Merge, GGUF and Ollama

**Date:** 2026-10-28 17:20 – 22:25; addendum 2026-10-29 12:00 – 14:51 (Qwen3.5-0.8B dq quants,
summary format penalty)  
**Machine:** joker (Ollama 0.19.0, llama.cpp in `~/.unsloth/llama.cpp`, TITAN V shared with a running llama-server)  
**Scripts:** `quantize_to_ollama_small.sh` (parameterized copy of `publish_to_ollama_unified.sh`, local
build only, `--push` to publish), `merge_dequant.py` (new, see below)  
**Ollama tags (local only, not pushed):** `stratosphere/qwen3.5-0.8b-slips-immune-{summary,risk}:{q4_k_m,q5_k_m,q8_0}`,
`stratosphere/qwen3-0.6b-slips-immune-{summary,risk}[-dq]:{q4_k_m,q5_k_m,q8_0}`,
`stratosphere/qwen3.5-0.8b-slips-immune-{summary,risk}-dq:{q4_k_m,q5_k_m,q8_0}`

| Model | q4_k_m | q5_k_m | q8_0 |
|---|---|---|---|
| Qwen3-0.6B | 379 MB | 424 MB | 610 MB |
| Qwen3.5-0.8B | 505 MB | 552 MB | 775 MB |
| Qwen2.5-1.5B (published, for reference) | 986 MB | 1.1 GB | 1.6 GB |

### Build issues found and fixed

1. **Qwen3.5 MTP head.** The current llama.cpp converter adds Qwen3.5's multi-token-prediction head as an
   extra block (`block_count` 25, `nextn_predict_layers` 1); Ollama 0.19 refuses to load it
   (`qwen3next: layer 24 missing attn_qkv/attn_gate projections`). Converted with `--no-mtp`
   (`quantize_to_ollama_small.sh --no-mtp`). The MTP head is only used for speculative decoding and is
   not fine-tuned.
2. **Ollama ignores `max_completion_tokens`.** Our inference scripts send `max_completion_tokens`
   (what `serve_model.py` reads); Ollama's OpenAI endpoint only honours `max_tokens`, so generation was
   uncapped: one request generated 81,920 tokens in 464 s (the returned answer was still short, so the
   time is lost). Fixed by setting `PARAMETER num_predict` in the Modelfile
   (`--num-predict 1024` summary, `512` risk).
3. **Default system prompt.** The `qwen-2.5` chat template used in training and by `serve_model.py`
   inserts "You are Qwen, created by Alibaba Cloud. You are a helpful assistant." when a request has no
   system message; the risk training records are user-only, so the risk models were trained with it.
   The Ollama Modelfile template (copied from the published Qwen2.5 models) has no default. Added
   `SYSTEM` to the Modelfile. Effect measured on all 12 variants: within ±0.75 points on every score and
   without a consistent direction (runs without it kept in the JSONL as `... nosys`). **The published
   Qwen2.5 Ollama models (summarization, risk, unified) also lack this default.**

### Finding: the standard QLoRA merge loses part of the fine-tuning for Qwen3-0.6B

The first GGUF results for Qwen3-0.6B risk were ~3 points below its NF4 result at **every** quant
level, q8_0 included. Since q8_0 is nearly lossless, the cause had to be upstream of the quantization.
Same merged model, same 12 incidents, greedy decoding, on the A40:

| Inference of the merged model | Specific IPs/ports cited per cause analysis | Words |
|---|---|---|
| NF4 (`serve_model_small.py --quant 4bit`, the evaluated setting) | 1–5 (mean 3.0) | ~190 |
| fp16 | 0 (one answer 1) | ~150 |
| bf16 | 0 (one answer 1) | ~145 |
| GGUF q8_0 via Ollama (6 incidents) | 0 | ~140 |

So the GGUF quants faithfully reproduce the merged model at full precision; it is NF4 serving that
behaves differently. The adapters are trained with QLoRA on a 4-bit base
(`unsloth/Qwen3-0.6B-unsloth-bnb-4bit`), but unsloth's `save_pretrained_merged(..., "merged_16bit")`
adds the LoRA delta to the **original 16-bit** weights. For a 0.6B model the difference between the two
bases is large enough to change the behaviour; quantizing to NF4 again at serving time brings the base
back close to what the adapter was trained on.

`merge_dequant.py` merges the adapter into the **dequantized 4-bit base** instead (exactly the weights
used in training). With that merge, full precision behaves like NF4 again: fp16 / bf16 cite 2 specifics
per answer on average, ~175 words. Quants built from it are labelled `dq`.

For Qwen3.5-0.8B the base is quantized at load time by unsloth (`unsloth/Qwen3.5-0.8B` with
`load_in_4bit`), not a pre-quantized checkpoint. `merge_dequant.py --unsloth` loads the adapter through
unsloth exactly as in training and replaces the 186 quantized layers of the merged_16bit checkpoint with
dequant(4-bit) + LoRA delta (relative change ~9% per layer, the NF4 rounding error; vision tower and MTP
head kept). Unlike Qwen3-0.6B, the dq quants are **not** better: risk 27.97–29.45 vs 28.82–29.27 with
the standard merge, summary 16.79–17.91 vs 16.11–17.83, differences in both directions and within judge
noise. Qwen3.5-0.8B does not need the dequantized merge. For the published Qwen2.5-1.5B models the B9
GGUF results matched NF4, so the effect is small at that size too. At full precision the picture is
different for the summary models: see [Full Precision (BF16) — Summary](MODEL_EVALUATION_REPORT.md#full-precision-bf16--summary)
in the evaluation report.

---

## Published Models

**Date:** 2026-11-04

- **Hugging Face (new):** `stratosphere/qwen3.5-0.8b-slips-immune-summarization` and
  `stratosphere/qwen3.5-0.8b-slips-immune-risk` — BF16 weights (dq merge, vision encoder kept, loads as
  text-only with `AutoModelForCausalLM`; tested with Transformers 5.17), GGUF q4_k_m / q5_k_m / q8_0 in
  `gguf/`, training `config.yaml`, model card with the pointwise scores and Pi speeds. No Ollama tags for
  the 0.8B models.
- **Qwen3-0.6B is not published.** It was trained and evaluated like the other models, but it is not
  recommended for deployment (unstable summaries across quant levels, largest slowdown on long incidents;
  see the evaluation report). Its configs are in this repository.
- **Qwen2.5-1.5B Ollama tags fixed (#29):** all 8 summarization / risk tags re-pushed with the default
  `SYSTEM`, `num_ctx 8192` and `num_predict` (1024 / 512); model blobs unchanged (verified against the
  registry). The unified model's tags are unchanged.
- **Qwen2.5-1.5B model cards updated:** exact training prompts (the cards' summary prompt lacked the
  examples block and three rules, the risk prompt one rule), default system prompt documented, pointwise
  scores and Pi speeds; the old listwise results removed. The unified card is unchanged.
