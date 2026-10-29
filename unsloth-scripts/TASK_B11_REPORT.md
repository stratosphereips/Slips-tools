# TASK B11 — Fine-Tuning Smaller, More Recent Models

**Plan:** `TASK_B11_PLAN.md`  
**Goal:** check whether smaller, newer base models fine-tuned exactly like the Qwen2.5-1.5B
standalone models (B6 summary, B7 risk) perform better or similarly.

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

Evaluation: see the next section.

---

## Evaluation — Standalone Summary and Risk Models

**Date:** 2026-10-27 12:51 – 2026-10-28 12:42  
**Inference:** training machine (A40), 2026-10-27, finished 17:17  
**Judging:** joker, judge `gpt-oss-120b` on e-infra (`https://llm.ai.e-infra.cz/v1`, max 4 parallel requests)  
**Scripts:** `alert_summary/evaluate_pointwise.py`, `alert_summary/analyze_pointwise.py` (new);
`unsloth-scripts/serve_model_small.py` (copy of `serve_model.py` with `--chat-template-kwargs`)  
**Results:** `alert_summary/results/pointwise/` — `{summary,risk}_gpt-oss-120b.jsonl` (one line per
judgment), reports `risk_b11_report.md` and `summary_b11_v2_report.md` (all 9 models),
`risk_baselines_report.md` and `summary_baselines_v2_report.md` (the 5 baselines only)  
**Model answers:** `unsloth-scripts/eval_results/b11/{summary,risk}_{qwen3_0.6b,qwen3.5_0.8b}_{ft,base}.json`

### Why a new judge protocol

The `qwen3.5` model used as the risk judge is no longer served by e-infra (HTTP 500), so the
baselines had to be re-judged anyway. We used this to make the summary and risk evaluations
the same (issues #20, #22, #23). The old scripts (`evaluate_summaries.py`, `evaluate_risk.py`)
are kept unchanged to reproduce the published numbers; the published model cards are not updated.

| | Old summary judge | Old risk judge | New (both tasks) |
|---|---|---|---|
| Judge model | `gpt-oss-120b` | `qwen3.5` (down) | `gpt-oss-120b` |
| Answers per call | 5 together, ranked | 5 together, ranked | 1 (pointwise, model name hidden, absolute scores) |
| Criteria | one loose 1-10 score | 3 anchored criteria for cause + 3 for risk | anchored criteria for every aspect; cause and risk unchanged |
| Summary text judged | summary + behavior analysis (N/A for the fine-tuned model) | — | summary only |
| Temperature | 0.3 | 0.3 | 0 |
| DAG in prompt | full | cut at 6000 chars (20/67 incidents cut) | full |

Win rate and mean rank are computed afterwards among the models compared (ties split). For
risk the winner of an incident is the model with the highest cause + risk total.

**Judge choice.** Pilot on 10 incidents × 5 baselines with `gpt-oss-120b` and
`qwen3.8-flash-next`: no parse failures with either; `gpt-oss-120b` ~19 s per call vs 36–47 s;
Spearman of scores between the judges 0.74 (summary) and 0.67 (risk); the same model ordering.
`gpt-oss-120b` was chosen (faster, known size).

### Inference

Same settings as the Qwen2.5-1.5B baselines: models served with `serve_model_small.py --quant 4bit`
(NF4), summary with `run_finetuned_inference.py --prompt-format merged --max-completion-tokens 1024
--max-input-tokens 4096`, risk with `run_finetuned_inference_risk.py --max-completion-tokens 512
--max-input-tokens 4096`. The untuned Qwen3-0.6B was served with `enable_thinking=false` (it thinks
by default); the untuned Qwen3.5-0.8B template does not think by default. All 47 summary and 67
risk answers complete for the 4 models, no empty answers, no thinking tags.

Qwen3.5 inference is slow on the A40 (7–10 tokens/s) because `flash-linear-attention` and
`causal_conv1d` are not installed; this does not affect the answers.

### Summary rubric revision (pointwise-v2)

The first summary rubric (`pointwise-v1`) ranked the **untuned** small models first (Qwen3.5-0.8B
24.60/40, Qwen3-0.6B 21.11, GPT-4o-mini 17.77). The cause: the DAG given as input is already in
the output format (bullets, time ranges, Slips severity labels) and the untuned models largely
copy it. Share of the summary's event text (word 5-grams) found verbatim in the DAG:

| Model | Copied from DAG |
|---|---|
| GPT-4o / GPT-4o-mini | 1.2% / 2.3% |
| Qwen2.5 1.5B / 3B (untuned) | 9.8% / 8.8% |
| Qwen2.5 1.5B FT, Qwen3-0.6B FT, Qwen3.5-0.8B FT | 8–10% |
| Qwen3-0.6B (untuned) | 49.3% |
| Qwen3.5-0.8B (untuned) | 64.3% |

The v1 judge treated the DAG's severity labels as correct answers. Example, incident `f526ffff`
(24 IGMP multicast events labelled HIGH by Slips): GPT-4o relabelled them INFO — exactly the
prompt's own example — and got severity 2/10 ("contradicting the raw data"); the untuned
Qwen3.5-0.8B kept HIGH and got 9/10 ("labels match the raw DAG exactly"). This is the paradox
already noted in `TODO.md`.

`pointwise-v2` changes only the summary rubric:
1. The judge is told that the DAG's severity labels are assigned automatically by Slips, are not
   ground truth, and that the task asks for an independent reassessment; copying the labels earns
   no credit by itself.
2. The header shows the share of the summary's event text copied from the DAG (next to the word
   count and the size relative to the DAG).
3. *Clarity* became *Translation and Clarity*: restating the DAG's technical descriptions scores 1-3.

Pilot on 10 incidents × 9 models: on `f526ffff` GPT-4o went from 2 to 9 on severity, the untuned
Qwen3.5-0.8B from 9 to 2. Then all 423 summary judgments were re-run (0 failures). The v1 results
are kept in the same JSONL; every record stores its rubric version and `analyze_pointwise.py`
refuses to mix versions (`--rubric`). Cause and risk stay on `pointwise-v1`.

### Results — Summary (47 incidents, rubric pointwise-v2)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o-mini | 20.74 | 5.19 | 29.8% | 3.14 |
| GPT-4o | 19.53 | 4.88 | 27.7% | 3.83 |
| Qwen2.5 1.5B FT (baseline) | **17.49** | 4.37 | 12.8% | 4.65 |
| **Qwen3.5-0.8B FT** | **17.38** | 4.35 | 4.3% | 4.50 |
| **Qwen3-0.6B FT** | **16.85** | 4.21 | 1.1% | 4.99 |
| Qwen3-0.6B (untuned) | 16.64 | 4.16 | 9.6% | 4.83 |
| Qwen3.5-0.8B (untuned) | 15.96 | 3.99 | 12.8% | 5.19 |
| Qwen2.5 3B | 13.19 | 3.30 | 2.1% | 6.43 |
| Qwen2.5 1.5B | 11.23 | 2.81 | 0.0% | 7.45 |

Per criterion (mean, 1-10):

| Model | Evidence coverage | Severity assessment | Grouping and conciseness | Translation and clarity |
|---|---|---|---|---|
| GPT-4o-mini | 3.00 | 3.96 | 6.13 | 7.66 |
| GPT-4o | 3.21 | 3.98 | 5.66 | 6.68 |
| Qwen2.5 1.5B FT | 2.79 | 3.49 | 5.09 | 6.13 |
| Qwen3.5-0.8B FT | 2.57 | 3.49 | 4.94 | 6.38 |
| Qwen3-0.6B FT | 2.98 | 3.32 | 4.72 | 5.83 |
| Qwen3-0.6B (untuned) | 4.70 | 2.96 | 4.51 | 4.47 |
| Qwen3.5-0.8B (untuned) | 5.09 | 3.11 | 3.96 | 3.81 |
| Qwen2.5 3B | 2.15 | 2.34 | 3.89 | 4.81 |
| Qwen2.5 1.5B | 1.98 | 1.96 | 3.47 | 3.83 |

Qwen2.5 3B has one empty answer (incident `c012d33a`, already empty in the original data), scored
1 on every criterion.

### Results — Cause and Risk (67 incidents, rubric pointwise-v1)

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Win rate | Mean rank |
|---|---|---|---|---|---|
| **Qwen3-0.6B FT** | 17.37 | 12.73 | **30.10** | 23.9% | 2.95 |
| **Qwen3.5-0.8B FT** | 16.72 | 13.07 | **29.79** | 18.2% | 3.28 |
| GPT-4o | 16.61 | 13.01 | 29.63 | 24.4% | 3.15 |
| GPT-4o-mini | 16.37 | 12.84 | 29.21 | 16.2% | 3.76 |
| Qwen2.5 1.5B FT (baseline) | 16.15 | 12.36 | **28.51** | 10.7% | 3.86 |
| Qwen2.5 3B | 12.33 | 12.31 | 24.64 | 3.0% | 6.69 |
| Qwen2.5 1.5B | 12.91 | 11.04 | 23.96 | 1.5% | 7.04 |
| Qwen3-0.6B (untuned) | 13.04 | 10.78 | 23.82 | 0.0% | 7.19 |
| Qwen3.5-0.8B (untuned) | 14.16 | 9.28 | 23.45 | 2.2% | 7.09 |

Per-criterion and per-category tables: `risk_b11_report.md`.

### Observations

- **Risk:** both fine-tuned small models score slightly above the Qwen2.5-1.5B fine-tuned
  baseline (30.1 and 29.8 vs 28.5 /60) and are level with GPT-4o (29.6). Fine-tuning adds about
  6 points over the untuned versions, which are last.
- **Summary:** both fine-tuned small models are level with the baseline (17.4 and 16.9 vs 17.5 /40),
  below GPT-4o-mini and GPT-4o.
- **So the answer to B11: models about 2× (0.8B) and 2.5× (0.6B) smaller give the same quality as the Qwen2.5-1.5B
  standalone models**, slightly better on risk. Neither new model is clearly better than the other:
  Qwen3.5-0.8B is a bit ahead on summary, Qwen3-0.6B on risk. Qwen3-0.6B is smaller and faster
  to train and serve.
- **The summary gain from fine-tuning is small** (0.2–1.4 points over the untuned models, vs about
  6 on risk). The untuned models still get the best evidence-coverage scores because copying the
  DAG keeps every detail, but they lose on severity, grouping and translation.
- **Evidence coverage is low for every model (2–3 /10).** The judge penalizes the missing IPs and
  counts that grouping removes, even though the task asks for grouping. It is consistent across
  models, so it lowers absolute scores but not the ranking.
- **Win rates** with 9 models are noisy (many near-ties per incident); mean score and mean rank
  are the more reliable measures.
- The scores are not comparable with the published numbers (different judge, protocol and
  rubric). In the new protocol the five baselines were judged the same way, so the comparison
  within these tables is like-for-like.

### Next Step

Quantization and Ollama (plan step 5), see the next section.

---

## Quantization — GGUF / Ollama (q4_k_m, q5_k_m, q8_0)

**Date:** 2026-10-28 17:20 – 22:25  
**Machine:** joker (Ollama 0.19.0, llama.cpp in `~/.unsloth/llama.cpp`, TITAN V shared with a running llama-server)  
**Scripts:** `quantize_to_ollama_small.sh` (parameterized copy of `publish_to_ollama_unified.sh`, local
build only, `--push` to publish), `merge_dequant.py` (new, see below)  
**Inference:** same scripts and limits as the NF4 runs (`run_finetuned_inference.py --prompt-format merged`,
1024 / 512 completion tokens, 4096 input tokens) against Ollama's OpenAI endpoint; 47 summary / 67 risk
incidents, all complete, no errors, no thinking tags  
**Judge:** `gpt-oss-120b`, summary `pointwise-v2`, cause/risk `pointwise-v1`, added to the same JSONL files  
**Results:** `alert_summary/results/pointwise/{summary,risk}_b11_quant_report.md`;
answers in `eval_results/b11/quant/`  
**Ollama tags (local only, not pushed):** `stratosphere/qwen3.5-0.8b-slips-immune-{summary,risk}:{q4_k_m,q5_k_m,q8_0}`,
`stratosphere/qwen3-0.6b-slips-immune-{summary,risk}[-dq]:{q4_k_m,q5_k_m,q8_0}`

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

For Qwen3.5-0.8B the base is quantized on the fly (`unsloth/Qwen3.5-0.8B`) and its standard-merge quants
are already within ~0.5–1 point of NF4, so it was not re-merged. For the published Qwen2.5-1.5B models the
B9 GGUF results matched NF4, so the effect is small at that size.

### Results — Cause and Risk (67 incidents)

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Win rate* | Mean rank* |
|---|---|---|---|---|---|
| Qwen3-0.6B FT (NF4) | 17.37 | 12.73 | **30.10** | 13.2% | 5.27 |
| Qwen3.5-0.8B FT (NF4) | 16.72 | 13.07 | **29.79** | 7.7% | 6.01 |
| GPT-4o | 16.61 | 13.01 | 29.63 | 12.9% | 5.92 |
| **Qwen3.5-0.8B FT q4_k_m** | 16.52 | 12.75 | **29.27** | 16.4% | 6.38 |
| GPT-4o-mini | 16.37 | 12.84 | 29.21 | 8.8% | 6.91 |
| **Qwen3-0.6B FT dq q5_k_m** | 16.51 | 12.46 | **28.97** | 8.8% | 6.85 |
| Qwen3.5-0.8B FT q8_0 | 16.04 | 12.85 | 28.90 | 5.7% | 7.04 |
| Qwen3.5-0.8B FT q5_k_m | 15.84 | 12.99 | 28.82 | 2.1% | 7.28 |
| Qwen2.5 1.5B FT (NF4, baseline) | 16.15 | 12.36 | 28.51 | 6.5% | 7.19 |
| Qwen3-0.6B FT dq q8_0 | 16.15 | 12.16 | 28.31 | 8.7% | 8.10 |
| Qwen3-0.6B FT dq q4_k_m | 15.85 | 12.27 | 28.12 | 4.5% | 8.13 |
| Qwen3-0.6B FT q5_k_m (standard merge) | 15.04 | 12.34 | 27.39 | 3.7% | 9.51 |
| Qwen3-0.6B FT q4_k_m (standard merge) | 14.90 | 12.33 | 27.22 | 0.4% | 9.61 |
| Qwen3-0.6B FT q8_0 (standard merge) | 14.21 | 12.04 | 26.25 | 0.5% | 10.81 |

\* among the 14 models in this table.

### Results — Summary (47 incidents, rubric pointwise-v2)

| Model | Summary (/40) | Template placeholders left in the answer |
|---|---|---|
| GPT-4o-mini | 20.74 | — |
| Qwen3-0.6B FT q5_k_m (standard merge) | 20.30 | 0/47 |
| Qwen3-0.6B FT q8_0 (standard merge) | 20.02 | 0/47 |
| GPT-4o | 19.53 | — |
| Qwen3-0.6B FT dq q8_0 | 17.98 | 39/47 |
| **Qwen3.5-0.8B FT q4_k_m** | **17.83** | 0/47 |
| Qwen3.5-0.8B FT q8_0 | 17.62 | 0/47 |
| Qwen2.5 1.5B FT (NF4, baseline) | 17.49 | — |
| Qwen3-0.6B FT q4_k_m (standard merge) | 17.45 | 27/47 |
| Qwen3.5-0.8B FT (NF4) | 17.38 | 0/47 |
| Qwen3-0.6B FT (NF4) | 16.85 | 0/47 |
| Qwen3.5-0.8B FT q5_k_m | 16.11 | 0/47 |
| Qwen3-0.6B FT dq q5_k_m | 15.02 | 7/47 |
| Qwen3-0.6B FT dq q4_k_m | 14.47 | 21/47 |

"Template placeholders": the answer keeps text from the prompt's format, e.g.
`Severity breakdown: [Your calculated breakdown, e.g., "High: 5, Medium: 3, Info: 2"]` or
`[CRITICAL, HIGH, MEDIUM, INFO]`. The judge hardly penalizes it (dq q8_0 has it in 39/47 answers and
scores 18.0) — a weakness of the summary rubric to fix in a v3.

### Observations

- **Qwen3.5-0.8B quantizes cleanly.** All three quants stay close to NF4 on both tasks (risk 28.8–29.3
  vs 29.8; summary 16.1–17.8 vs 17.4) and match or beat the Qwen2.5-1.5B NF4 baseline on risk. q4_k_m is
  the best of the three on both tasks and the smallest (505 MB, about half of Qwen2.5-1.5B q4_k_m).
- **Qwen3-0.6B needs the dequantized merge for GGUF.** With it, risk recovers from 26.3–27.4 to
  28.1–29.0 (NF4 30.1). Its summary model is unstable: depending on small numerical differences it
  either writes a clean summary or leaves prompt placeholders, and scores swing from 14.5 to 20.3 with
  no relation to the quant level. Not suitable for summary deployment as is.
- **Quant level matters little** compared with the effects above; no variant is consistently better
  than another at the same merge.
- **Recommended for deployment / Raspberry Pi 5: Qwen3.5-0.8B q4_k_m** for both tasks.

### Next Step

Raspberry Pi 5 benchmarks (plan step 6) with the Qwen3.5-0.8B quants (and Qwen3-0.6B dq risk for
comparison). Before publishing (step 7): decide whether to re-merge the Qwen3.5 adapters with
`merge_dequant.py` too, and whether to add the default `SYSTEM` and `num_predict` to the published
Qwen2.5 Ollama models.
