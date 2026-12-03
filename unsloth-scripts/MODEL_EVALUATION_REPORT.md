# Evaluation of the Fine-Tuned and Quantized Models (NLnet Task B10)

**Project:** Slips Immune I (NLnet 2024-04-415)  
**Task:** evaluate the fine-tuned and quantized models for flow analysis (incident summarization) and
security decisions (cause and risk assessment) on real incidents produced by Slips, and report the results.  
**Models evaluated:** Qwen2.5-1.5B, Qwen3-0.6B and Qwen3.5-0.8B, fine-tuned for summary and risk; how the small
models were trained is in [`SMALL_MODELS_FINETUNING.md`](SMALL_MODELS_FINETUNING.md) (NLnet task 37).  
**Baselines:** GPT-4o, GPT-4o-mini, untuned Qwen2.5-1.5B / 3B, untuned Qwen3-0.6B / Qwen3.5-0.8B

Contents: judge protocol and results at full and 4-bit precision; quantized GGUF models; full precision
(BF16); Raspberry Pi 5 benchmark; recommendation.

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
| Qwen2.5 1.5B | 11.19 | 2.80 | 0.0% | 7.46 |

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
| Qwen2.5 1.5B | 1.98 | 1.91 | 3.47 | 3.83 |

Qwen2.5 3B has one empty answer (incident `c012d33a`, already empty in the original data), scored
1 on every criterion. Summary scores include the format penalty for unfilled template text added on
2026-10-29 (see the quantization section below); among these models it only affects Qwen2.5 1.5B (2 answers,
11.23 → 11.19) and Qwen2.5 3B (3 answers, already scored 1 on severity).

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
- **So the answer to the task: models about 2× (0.8B) and 2.5× (0.6B) smaller give the same quality as the Qwen2.5-1.5B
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

---

## Quantization — GGUF / Ollama (q4_k_m, q5_k_m, q8_0)

**Date:** 2026-10-28 17:20 – 22:25; addendum 2026-10-29 12:00 – 14:51 (Qwen3.5-0.8B dq quants,
summary format penalty)  
**Machine:** joker (Ollama 0.19.0, llama.cpp in `~/.unsloth/llama.cpp`, TITAN V shared with a running llama-server)  
**Scripts:** `quantize_to_ollama_small.sh` (parameterized copy of `publish_to_ollama_unified.sh`, local
build only, `--push` to publish), `merge_dequant.py` (see the fine-tuning report)  
**Inference:** same scripts and limits as the NF4 runs (`run_finetuned_inference.py --prompt-format merged`,
1024 / 512 completion tokens, 4096 input tokens) against Ollama's OpenAI endpoint; 47 summary / 67 risk
incidents, all complete, no errors, no thinking tags  
**Judge:** `gpt-oss-120b`, summary `pointwise-v2` with the format penalty, cause/risk `pointwise-v1`,
added to the same JSONL files  
**Results:** `alert_summary/results/pointwise/{summary,risk}_b11_quant_report.md`;
answers in `eval_results/b11/quant/`  
**Ollama tags (local only, not pushed):** `stratosphere/qwen3.5-0.8b-slips-immune-{summary,risk}:{q4_k_m,q5_k_m,q8_0}`,
`stratosphere/qwen3-0.6b-slips-immune-{summary,risk}[-dq]:{q4_k_m,q5_k_m,q8_0}`,
`stratosphere/qwen3.5-0.8b-slips-immune-{summary,risk}-dq:{q4_k_m,q5_k_m,q8_0}`

| Model | q4_k_m | q5_k_m | q8_0 |
|---|---|---|---|
| Qwen3-0.6B | 379 MB | 424 MB | 610 MB |
| Qwen3.5-0.8B | 505 MB | 552 MB | 775 MB |
| Qwen2.5-1.5B (published, for reference) | 986 MB | 1.1 GB | 1.6 GB |

How the GGUF files were built (MTP head, `num_predict`, default system prompt, and the dequantized
merge `merge_dequant.py`) is described in [`SMALL_MODELS_FINETUNING.md`](SMALL_MODELS_FINETUNING.md#5-the-surprise-merging-the-adapter) (sections 5 and 6). Below, "dq" =
adapter merged into the dequantized 4-bit base.

### Results — Cause and Risk (67 incidents)

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Win rate* | Mean rank* |
|---|---|---|---|---|---|
| Qwen3-0.6B FT (NF4) | 17.37 | 12.73 | **30.10** | 10.2% | 6.39 |
| Qwen3.5-0.8B FT (NF4) | 16.72 | 13.07 | **29.79** | 5.7% | 7.30 |
| GPT-4o | 16.61 | 13.01 | 29.63 | 10.5% | 7.17 |
| Qwen3.5-0.8B FT dq q8_0 | 16.46 | 12.99 | 29.45 | 2.8% | 6.95 |
| **Qwen3.5-0.8B FT q4_k_m** | 16.52 | 12.75 | **29.27** | 15.7% | 7.78 |
| GPT-4o-mini | 16.37 | 12.84 | 29.21 | 7.2% | 8.36 |
| Qwen3.5-0.8B FT dq q5_k_m | 16.36 | 12.63 | 28.99 | 8.7% | 8.14 |
| **Qwen3-0.6B FT dq q5_k_m** | 16.51 | 12.46 | **28.97** | 7.8% | 8.28 |
| Qwen3.5-0.8B FT q8_0 | 16.04 | 12.85 | 28.90 | 4.8% | 8.58 |
| Qwen3.5-0.8B FT q5_k_m | 15.84 | 12.99 | 28.82 | 0.5% | 8.84 |
| Qwen2.5 1.5B FT (NF4, baseline) | 16.15 | 12.36 | 28.51 | 6.0% | 8.75 |
| Qwen3-0.6B FT dq q8_0 | 16.15 | 12.16 | 28.31 | 8.5% | 9.78 |
| Qwen3-0.6B FT dq q4_k_m | 15.85 | 12.27 | 28.12 | 4.5% | 9.91 |
| Qwen3.5-0.8B FT dq q4_k_m | 15.69 | 12.28 | 27.97 | 3.7% | 10.42 |
| Qwen3-0.6B FT q5_k_m (standard merge) | 15.04 | 12.34 | 27.39 | 2.7% | 11.61 |
| Qwen3-0.6B FT q4_k_m (standard merge) | 14.90 | 12.33 | 27.22 | 0.3% | 11.61 |
| Qwen3-0.6B FT q8_0 (standard merge) | 14.21 | 12.04 | 26.25 | 0.5% | 13.14 |

\* among the 17 models in this table. "dq" = adapter merged into the dequantized 4-bit base; the
Qwen3.5-0.8B quants without "dq" use the standard merge.

### Results — Summary (47 incidents, rubric pointwise-v2 with format penalty)

| Model | Summary (/40) | Win rate* | Mean rank* | Answers penalized |
|---|---|---|---|---|
| GPT-4o-mini | 20.74 | 11.7% | 6.20 | 0 |
| Qwen3-0.6B FT q5_k_m (standard merge) | 20.30 | 13.8% | 6.20 | 0 |
| Qwen3-0.6B FT q8_0 (standard merge) | 20.02 | 24.5% | 6.46 | 0 |
| GPT-4o | 19.53 | 17.0% | 7.51 | 0 |
| Qwen3.5-0.8B FT dq q8_0 | 17.91 | 4.3% | 8.21 | 0 |
| **Qwen3.5-0.8B FT q4_k_m** | **17.83** | 4.3% | 8.50 | 0 |
| Qwen3.5-0.8B FT dq q4_k_m | 17.81 | 4.3% | 8.60 | 0 |
| Qwen3.5-0.8B FT q8_0 | 17.62 | 6.4% | 8.84 | 0 |
| Qwen2.5 1.5B FT (NF4, baseline) | 17.49 | 2.1% | 8.68 | 0 |
| Qwen3.5-0.8B FT (NF4) | 17.38 | 2.1% | 8.82 | 0 |
| Qwen3-0.6B FT (NF4) | 16.85 | 2.1% | 9.56 | 0 |
| Qwen3.5-0.8B FT dq q5_k_m | 16.79 | 0.0% | 9.68 | 0 |
| Qwen3-0.6B FT dq q8_0 | 16.11 | 0.0% | 10.51 | 39 |
| Qwen3.5-0.8B FT q5_k_m | 16.11 | 4.3% | 10.31 | 0 |
| Qwen3-0.6B FT q4_k_m (standard merge) | 15.96 | 1.1% | 10.48 | 27 |
| Qwen3-0.6B FT dq q5_k_m | 14.68 | 0.0% | 11.93 | 7 |
| Qwen3-0.6B FT dq q4_k_m | 13.83 | 2.1% | 12.51 | 21 |

\* among the 17 models in this table.

**Format penalty (added 2026-10-29, Slips-tools #31).** Some Qwen3-0.6B quants leave part of the
prompt's output format unfilled, almost always the severity breakdown line:
`Severity breakdown: [Your calculated breakdown, e.g., "High: 5, Medium: 3, Info: 2"]` or
`Severity breakdown: [CRITICAL, HIGH, MEDIUM, INFO]`. The judge did not penalize this: within the same
model, answers with it scored no lower than answers without (dq q8_0: 19.6 vs 10.1). A rubric revision
that showed the leftover text to the judge and asked it to cap the scores was piloted on 8 incidents ×
4 models and had no effect, so it was dropped. Instead, `evaluate_pointwise.py` now detects the
leftover template text with a regex and stores it in each summary record (existing records were
backfilled), and `analyze_pointwise.py` applies a fixed penalty: **severity_assessment = 1** (the
severity breakdown was not done), and if an event line still holds a template instruction,
**evidence_coverage and translation_clarity are capped at 3**. The judge's raw scores stay in the
JSONL (`--no-format-penalty` reports them). Effect on the affected models (/40): Qwen3-0.6B q4_k_m
17.45 → 15.96, dq q4_k_m 14.47 → 13.83, dq q5_k_m 15.02 → 14.68, dq q8_0 17.98 → 16.11; untuned
Qwen2.5 1.5B 11.23 → 11.19. All other models, including every Qwen3.5-0.8B variant and every NF4
fine-tuned model, have no unfilled template text and are unchanged. The system-prompt comparison
(`... nosys`) stays within ±0.75 with the penalty.

The pilot also showed that the judge is noisy per incident even at temperature 0: adding one line to
the prompt header moved single GPT-4o scores by up to 11 points (31 → 20, 17 → 28). Means over 47
incidents are stable enough for the comparisons here, but differences below ~1 point are not
meaningful.

### Observations

- **Qwen3.5-0.8B quantizes cleanly.** All six quants (standard and dq merge) stay close to NF4 on both
  tasks (risk 28.0–29.5 vs 29.8; summary 16.1–17.9 vs 17.4) and match or beat the Qwen2.5-1.5B NF4
  baseline. The dequantized merge brings no consistent gain for this model.
- **Qwen3-0.6B needs the dequantized merge for GGUF risk.** With it, risk recovers from 26.3–27.4 to
  28.1–29.0 (NF4 30.1). Its summary model is unstable across quants: some write clean summaries
  (standard q5_k_m / q8_0, 20.0–20.3), others leave the severity breakdown unfilled in 7–39 of 47
  answers (13.8–16.1 after the penalty), with no relation to the quant level or merge. Not suitable for
  summary deployment as is.
- **Quant level matters little** compared with the effects above; differences between quants of the same
  model and merge are mostly within judge noise.
- The first recommendation here (Qwen3.5-0.8B q4_k_m, standard merge) is superseded by the
  [final recommendation](#recommendation) below, which uses the dequantized merge for all models.

## Quantization — Qwen2.5-1.5B Under the Same Judge

**Date:** 2026-10-30 (judged 12:53–13:05)  
**Machine:** training machine (`~/b11_eval/run_q25_quant.sh`, Ollama 0.19 in `~/ollama019`), judge on e-infra  
**Answers:** `eval_results/b11/quant/{summary,risk}_qwen2.5-1.5b-{std,dq}_{q4_k_m,q5_k_m,q8_0}.json`  
**Results:** added to `alert_summary/results/pointwise/{summary,risk}_b11_quant_report.md`

The comparison above had Qwen2.5-1.5B only as NF4, while the small models were also judged as GGUF
quants. To compare like for like, the published Qwen2.5-1.5B summary and risk models were quantized with
the same script and settings (`SYSTEM` default, `num_predict`, 8192 context), once from the standard
merge (the published weights) and once with `merge_dequant.py` ("dq"), and judged with the same rubrics
and format penalty.

| Qwen2.5-1.5B FT | q4_k_m | q5_k_m | q8_0 |
|---|---|---|---|
| Risk (/60), standard merge | 29.13 | 28.96 | 29.07 |
| Risk (/60), dq | 28.46 | 28.52 | 29.33 |
| Summary (/40), standard merge | 16.06 | 16.79 | 18.19 |
| Summary (/40), dq | 15.77 | 17.45 | 19.02 |

NF4 baseline: risk 28.51, summary 17.49. Summaries with unfilled template text: standard q4_k_m 5 of 47,
dq q4_k_m 1; all others 0.

- **After quantization, the dequantized merge makes no consistent difference for Qwen2.5-1.5B**
  (differences in both directions, within judge noise), as for Qwen3.5-0.8B. At full precision it does:
  for the summary model the dq merge scores 21.94 in BF16 vs 16.13 for the standard merge (next section).
- **Qwen3.5-0.8B ≈ Qwen2.5-1.5B at half the size, once quantized.** Comparing the dq quants of both: risk
  27.97–29.45 vs 28.46–29.33, summary 16.79–17.91 vs 15.77–19.02. Qwen3.5-0.8B is the more stable across
  quant levels.

## Full Precision (BF16) — Summary

**Date:** 2026-11-20 (inference 15:20–16:25, judged 2026-11-20); re-run of Qwen2.5-1.5B 2026-11-21  
**Machine:** training machine (A40), `~/b11_eval/run_16bit.sh`, `run_16bit_run2.sh`; server
`~/b11_eval/serve_16bit.py` (copy of `serve_model_small.py` that loads bf16 instead of fp16 when no
quantization is given)  
**Inference:** same script and arguments as the NF4 and GGUF runs (`run_finetuned_inference.py
--prompt-format merged --max-completion-tokens 1024 --max-input-tokens 4096`), 47 incidents, greedy  
**Answers:** `eval_results/b11/bf16/summary_{qwen2.5-1.5b,qwen3.5-0.8b,qwen3-0.6b}-{dq,std}.json`,
re-run in `eval_results/b11/bf16_run2/`  
**Judge:** `gpt-oss-120b`, summary `pointwise-v2` with the format penalty, added to
`alert_summary/results/pointwise/summary_gpt-oss-120b.jsonl` as `... FT dq bf16` and
`... FT bf16 (standard merge)`

Until now every fine-tuned model was judged either in NF4 or as GGUF quants; the merged 16-bit models
themselves had never been judged. Both merges of each summary model, served in bf16 without
quantization (summary /40; differences are paired over the 47 incidents, 95% interval):

| Model | NF4 | BF16, standard merge | BF16, dq merge | dq q8_0 | dq q5_k_m | dq q4_k_m |
|---|---|---|---|---|---|---|
| Qwen2.5-1.5B | 17.49 | 16.13 | **21.94** | 19.02 | 17.45 | 15.77 |
| Qwen3.5-0.8B | 17.38 | 18.19 | 17.51 | 17.91 | 16.79 | 17.81 |
| Qwen3-0.6B | 16.85 | **18.70** | 15.32 (35 penalized) | 16.11 (39) | 14.68 (7) | 13.83 (21) |

GPT-4o 19.53, GPT-4o-mini 20.74.

- **Qwen2.5-1.5B: the dq merge is much better at full precision.** 21.94 vs 16.13 for the standard merge
  (+5.8 ± 1.8), the best small model and level with GPT-4o (+2.4 ± 2.6). All four criteria improve
  (evidence 3.62, severity 4.21, grouping 6.72, translation 7.38). **Confirmed:** a second inference run
  produced the same 47 answers, and the judge scored them 21.94 (dq) and 16.28 (standard). The published
  Qwen2.5-1.5B summary weights are the standard merge.
- **Quantization costs Qwen2.5-1.5B most of that gain:** q8_0 −2.9 ± 2.0, q4_k_m −6.2. Once quantized the
  two merges score about the same, which is why the GGUF comparison above found no difference.
- **Qwen3.5-0.8B: no loss and no merge effect.** BF16 17.51 (dq) / 18.19 (standard), every quant 16.8–17.9,
  NF4 17.38; bf16 dq vs q4_k_m −0.3 ± 1.6.
- **Qwen3-0.6B: the dq merge hurts the summary model.** In BF16 the dq merge leaves the severity breakdown
  unfilled in 35 of 47 answers (15.32), the same failure as its dq quants; the standard merge is clean
  (18.70, +3.4 ± 2.1). This is the opposite of the risk result that motivated the dq merge (#30): which
  merge is better depends on the model and the task.
- The only evaluation set is the same 47 incidents; the re-run confirms the measurement, not that the
  gap holds on other incidents. Risk models were not tested in BF16.

## Raspberry Pi 5 Benchmark

**Date:** 2026-11-02 17:18 – 2026-11-03 15:12  
**Device:** Raspberry Pi 5, 8 GB RAM, 4 × Cortex-A76, NVMe, no GPU, no active cooling
(`ssh rpi`, via the lab gateway)  
**Runtimes:** Ollama 0.19.0 (upgraded from 0.9.3; service with `OLLAMA_KEEP_ALIVE=0`,
`OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_CONTEXT_LENGTH=8192`, `OLLAMA_DEBUG=1`) and llama.cpp `8fc0376`
(built on the Pi, `~/llama.cpp`)  
**Models:** the 18 dq quants (Qwen3-0.6B, Qwen3.5-0.8B, Qwen2.5-1.5B × summary/risk × q4_k_m/q5_k_m/q8_0),
the same GGUF files in both runtimes (`~/b11_models` on the Pi)  
**Scripts:** `rpi_bench/` — `prepare_prompts.py` (prompts), `bench_ollama.py`, `bench_llamacpp_server.py`
(real prompts), `bench_llamacpp.sh`, `bench_llamacpp_depth.sh` (llama-bench)  
**Results:** `rpi_bench/results_median.jsonl` (Ollama), `rpi_bench/results_llamacpp.jsonl`,
`rpi_bench/llamacpp_bench.jsonl`, `rpi_bench/llamacpp_depth.jsonl`

### Method

- **Prompts:** the 5 incidents closest to the median DAG length of each eval set (summary 414–437 words,
  risk 414–416 words; ~2,300 tokens per summary request, ~1,840 per cause or risk request), built with the
  exact prompt builders of the quality evaluation. One incident = summary + cause + risk (3 requests).
- **Same settings in both runtimes:** the prompt rendered as Ollama renders the Modelfile (ChatML with the
  default `SYSTEM`; llama.cpp gets the same text raw via `/completion` — prompt token counts agree within
  0.3%), 8192 context, `num_predict` 1024 / 512, stop tokens, temperature 0, 4 threads, every request
  evaluated from scratch (no prompt cache).
- **Procedure per model:** 60 s idle cooldown, cold load (load time recorded), all prompts of its task
  with the model kept loaded, timings from the runtime itself (prompt eval = time to first token,
  generation), resident memory of the runner, SoC temperature and throttle flags per request.
- **Long-incident probe** (Ollama, longest eval incident, 8192 prompt tokens): Qwen2.5-1.5B q8_0 summary
  1161 s; Qwen3.5-0.8B q4_k_m cause 618 s, risk 581 s. Median incidents are used for the full benchmark.

### Results — Time per Incident (summary + cause + risk)

| Model | Runtime | q4_k_m | q5_k_m | q8_0 |
|---|---|---|---|---|
| Qwen3.5-0.8B | llama.cpp | **2.3 min** | 2.5 min | **2.2 min** |
| | Ollama | 5.4 min | 6.0 min | 5.2 min |
| Qwen3-0.6B | llama.cpp | 3.1 min | 3.0 min | 2.6 min |
| | Ollama | 8.2 min | 8.7 min | 8.0 min |
| Qwen2.5-1.5B | llama.cpp | 3.7 min | 4.0 min | 5.0 min |
| | Ollama | 7.5 min | 8.9 min | 7.8 min |

### Results — Speed and Memory

Mean over all requests of each model (prompt processing / generation, tokens/s):

| Model | Runtime | q4_k_m | q5_k_m | q8_0 | Peak RAM |
|---|---|---|---|---|---|
| Qwen3.5-0.8B | llama.cpp | 98.5 / 10.8 | 88.1 / 10.4 | 117.2 / 8.4 | 2.0–2.5 GB |
| | Ollama | 31.6 / 6.4 | 27.3 / 6.5 | 33.4 / 5.5 | 1.5–1.8 GB |
| Qwen3-0.6B | llama.cpp | 93.8 / 7.5 | 85.2 / 7.1 | 108.7 / 6.3 | 3.6–4.0 GB |
| | Ollama | 16.0 / 6.8 | 15.0 / 6.6 | 16.4 / 5.8 | 1.6–1.8 GB |
| Qwen2.5-1.5B | llama.cpp | 49.9 / 7.7 | 41.5 / 7.0 | 35.4 / 5.0 | 2.7–3.9 GB |
| | Ollama | 16.0 / 7.8 | 13.4 / 7.0 | 16.8 / 5.4 | 1.3–1.9 GB |

Time to first token (median incidents): Ollama 61–146 s, llama.cpp 17–55 s. Model load: 1.3–3.5 s
(Ollama), 2.6–6.0 s (llama-server start).

### Results — Context Length and Flash Attention

The synthetic llama-bench run (`llamacpp_bench.jsonl`, empty context) gave much higher generation
speeds than the real prompts (Qwen3-0.6B q4_k_m: 23.5 vs 7.5 tok/s). `llama-bench -d 2048` (generation
after 2,048 tokens of context, q4_k_m, tokens/s):

| Model | Empty context | 2,048 tokens, `-fa off` | 2,048 tokens, `-fa on` | 2,048 tokens, `-fa on`, q8_0 KV cache |
|---|---|---|---|---|
| Qwen3-0.6B | 23.6 | **13.3** | 7.0 | 9.5 |
| Qwen3.5-0.8B | 13.7 | **13.0** | 11.2 | 11.6 |
| Qwen2.5-1.5B | 9.8 | **9.1** | 8.0 | 8.7 |

- **Flash attention slows generation on the Pi's CPU.** llama-server's default `-fa auto` turns it on;
  the `-fa on` column matches the real-prompt runs. `-fa off` is faster for every model (+90% Qwen3-0.6B,
  +16% Qwen3.5-0.8B, +14% Qwen2.5-1.5B). A q8_0 KV cache helps only with flash attention on.
- **KV cache size explains the rest.** Per token: Qwen3-0.6B ~115 KB (28 layers × 8 KV heads), Qwen2.5-1.5B
  ~28 KB (2 KV heads), Qwen3.5-0.8B ~12 KB (only 6 of its 24 layers use full attention). Qwen3-0.6B
  loses 44% of its generation speed at 2,048 tokens, the other two 5–8%. It also explains Qwen3-0.6B's
  higher RAM in llama.cpp.
- Ollama keeps flash attention off by default, so this is not why Ollama is slower; its prompt
  processing is the difference (3–7× slower than llama.cpp).

### Observations

- **llama.cpp is 1.6–3.1× faster than Ollama per incident**, mostly from prompt processing, which
  dominates the time on the Pi (incidents are ~2k tokens in, ~100–500 out). llama.cpp uses more RAM
  (up to 4 GB vs 1.9 GB), still well within 8 GB.
- **Qwen3.5-0.8B is the fastest model on the Pi** (2.2–2.5 min per incident with llama.cpp): it
  processes prompts fastest and its generation barely slows with context length.
- **Answers differ between runtimes.** Even greedy, only 4 of 135 answers are identical between Ollama
  and llama.cpp (mean text similarity 0.62): different numeric kernels make the outputs diverge after a
  few sentences. The judge scores come from Ollama answers; llama.cpp answers were not judged.
- **Repetition loop:** on incident `2971e7a7` (many near-identical reconnection events), Qwen3.5-0.8B
  q4_k_m and q5_k_m summaries repeat one bullet until the 1024-token cap, in both runtimes and in the
  quality evaluation (so already reflected in the scores); q8_0 does not. llama.cpp hit the cap on 2 more
  summaries (Qwen3-0.6B q4_k_m, Qwen2.5-1.5B q4_k_m).
- **Thermals:** without active cooling the SoC sat at 75–78 °C and reached 83–84 °C during the Ollama
  Qwen2.5-1.5B q4/q5 runs, where the soft limit was active (`throttled=0xe0008`); those two Ollama
  times are somewhat pessimistic.
- **Not measured:** end-to-end incident times with `-fa off` (expected ~10–20% lower for Qwen3.5-0.8B),
  judge scores for llama.cpp answers, and the Qwen3.5 MTP head for speculative decoding (GGUFs are built
  with `--no-mtp`).
## Recommendation

**Date:** 2026-11-04

- **Model: Qwen3.5-0.8B, dequantized merge**, for both summary and cause/risk. Same quality as
  Qwen2.5-1.5B at half the size (risk ~28–29.5 /60, on par with GPT-4o; summary ~17–18 /40), the
  fastest model on the Pi, and stable across quant levels.
  - **q4_k_m** (529 MB) where memory is tight; **q8_0** (812 MB) otherwise: equally fast on the Pi with
    llama.cpp (2.2 vs 2.3 min per incident), slightly better risk score, and no repetition loop.
  - All models are built with `merge_dequant.py` (adapter merged into the dequantized 4-bit base). For the
    quantized files it is required for Qwen3-0.6B risk and neutral for the other models. At full precision
    the merge matters and depends on the model (update 2026-11-23,
    [Full Precision (BF16)](#full-precision-bf16--summary)): dq is much better for the Qwen2.5-1.5B
    summary model, the same for Qwen3.5-0.8B, and worse for the Qwen3-0.6B summary model.
- **Runtime on the Pi: llama.cpp** (`llama-server -c 8192 --temp 0 -fa off`, `-n 1024` summary /
  `-n 512` risk), not Ollama: 2–3× faster per incident. Keep an output limit (repetition loop).
- **Cooling:** the Pi needs a heatsink or fan for sustained use.
- **Not recommended:** Qwen3-0.6B — unstable summaries across quants (unfilled template text) and the
  largest slowdown on long incidents. Qwen2.5-1.5B — once quantized, no quality gain over Qwen3.5-0.8B,
  twice the size, 1.6–2.3× slower on the Pi. At full precision (GPU) its dq-merged summary model is the
  best small model (21.94 /40), but those weights are not published.
