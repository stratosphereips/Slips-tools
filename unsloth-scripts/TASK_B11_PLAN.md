# Task B11 — Plan: Fine-Tuning Smaller, More Recent Models

**Date:** 2026-10-26  
**Status (2026-11-04):** steps 1–6 done; step 7 partly done (see [Status](#status-2026-11-04))  
**NLnet task:** B11 = NLnet Task 23 (adjusted in the 2026-07-10 amendment)

---

## Goal

B11 originally covered calling the Slips blocking tool from the LLM. That integration is
already done, so B11 was redefined:

> Evaluate fine-tuning very small language models (e.g. Qwen 0.6B) for the same security
> analysis tasks, to assess whether a much smaller model can still achieve acceptable
> performance while being lightweight enough to run efficiently on resource-constrained
> hardware such as a Raspberry Pi 5.

Approach: **replicate the standalone summarization (B6) and risk (B7) trainings exactly
as done for Qwen2.5-1.5B, swapping only the base model.**

---

## Candidate Models

Verified available as Unsloth builds on Hugging Face (2026-10-26):

| Model | Size | Role |
|-------|------|------|
| `unsloth/Qwen3.5-0.8B` | 0.8B | **Primary** — newest Qwen, closest to the "Qwen 0.6B" in the amendment |
| `unsloth/Qwen3-0.6B` | 0.6B | **Secondary** — smaller, mature llama.cpp/Ollama support; fallback if Qwen3.5 causes trouble |
| `unsloth/LFM2.5-1.2B-Instruct` / `unsloth/LFM2-700M` | 1.2B / 0.7B | Optional — non-Qwen comparison, designed for on-device use |
| `unsloth/gemma-3-270m-it` | 0.27B | Optional — lower bound on size |

Default scope: Qwen3.5-0.8B + Qwen3-0.6B × 2 tasks = 4 training runs.

---

## What Stays Identical to the Qwen2.5-1.5B Runs

| Item | Summary | Risk |
|------|---------|------|
| Training data | `train_dataset.json` | `risk_combined_train_dataset.json` (1328 records, cause+risk interleaved) |
| Training eval data | `eval_dataset.json` | `risk_combined_eval_dataset.json` (148 records) |
| Config base | `config_summary_4096_20gb.yaml` | `config_risk_4096_20gb.yaml` |
| Hyperparameters | LoRA r=64, alpha=64, RSLoRA, lr 2e-5, 3 epochs, seq 4096, 4-bit QLoRA | same |
| Evaluation set | 47 incidents (`filtered_eval.json` after 4096-token skip) | 67 incidents (`risk_filtered_eval.json` after 4096-token skip) |
| Judge | `gpt-oss-120b` @ e-infra | `qwen3.5` @ e-infra |
| Inference | `run_finetuned_inference.py` (separate prompt format) | `run_finetuned_inference_risk.py`, 1024 completion tokens |

Only `model_name` and `output_dir` change in the configs.

Because the new models train on the **same splits** as the Qwen2.5 standalone models, the
47/67 evaluation sets are held out for them too — the train/eval overlap problem in
`EVAL_DATA_LEAKAGE_ISSUE.md` does not apply to this comparison.

All training datasets are already on the training machine
(`~/slips-tools/unsloth-scripts/`); locally they are in `.attic/datasets/`.

---

## Environment

Training machine: `jupyter-catancar--nlnet.dyn.cloud.e-infra.cz` (user `jovyan`, via
`ProxyJump jump`, IPv6 only).

| Resource | Value |
|----------|-------|
| GPU | NVIDIA A40, 46 GB |
| CPU / RAM | 4 cores / 8 GB (container limits) |
| Python env | `~/venvs/unsloth` (persistent; `source ~/venvs/unsloth/bin/activate`) |
| Stack | torch 2.14.1+cu130, unsloth 2026.10.8, transformers 5.17.0, trl 1.15.0, peft 0.21.2 |

Smoke test (5 steps, unified v2 config) passed on 2026-10-26: load, format, mask, train,
eval, merge, generate. xformers does not load (falls back to PyTorch attention — fine).

---

## Steps

### 1. Make `train_qwen.py` model-agnostic
- Chat template is hardcoded (`get_chat_template(..., "qwen-2.5")`) and so are the
  masking markers (`<|im_start|>user\n` / `<|im_start|>assistant\n`). Move both into the
  config (`model.chat_template`, `model.instruction_part`, `model.response_part`), keeping
  the current values as defaults.
- Qwen3 / Qwen3.5: ChatML like Qwen2.5, but thinking mode must be disabled so training and
  inference don't produce empty `<think>` blocks.
- LFM / Gemma (if included): their own templates and markers.
- Check `serve_model.py` loads the new architectures; inference scripts send plain chat
  messages and should work unchanged.

**Done 2026-10-26** — implemented as new files (the baseline files are untouched):

| File | Purpose |
|------|---------|
| `train_small.py` | Copy of `train_qwen.py`; chat template + masking markers read from config (defaults = baseline); uses the text tokenizer of multimodal processors; prints records kept after response masking |
| `config_summary_qwen3-0.6b.yaml` / `config_risk_qwen3-0.6b.yaml` | Baseline configs with only `model_name`, `output_dir`, explicit chat format, GGUF export off |
| `config_summary_qwen3.5-0.8b.yaml` / `config_risk_qwen3.5-0.8b.yaml` | Same, plus LoRA on Qwen3.5 linear-attention projections (`in_proj_qkv`, `in_proj_z`, `out_proj`) |

Findings while probing the models on the training machine:
- Both load with `FastLanguageModel` and produce exactly the same ChatML text as Qwen2.5 with
  the `qwen-2.5` template (no `<think>` tags), with the same masking markers.
- Qwen3.5-0.8B is `Qwen3_5ForConditionalGeneration` (has a vision encoder, ~100M params,
  left untouched) with hybrid attention: 18 linear-attention + 6 full-attention layers. With
  the baseline target list only the 6 full-attention layers got attention adapters (4.1%
  trainable); the extra projections give every layer attention adapters, matching what r=64
  means for Qwen2.5.
- Baseline settings confirmed from the saved runs: published risk model = r=64, alpha 64,
  RSLoRA, lr 2e-5, 3 epochs (`config_risk_4096_20gb.yaml`); published summary model =
  same settings (`config_summary_4096_20gb.yaml`, HF model card), trained on
  `train_dataset.json` (system prompt + DAG). The docs page
  `finetuning_summarization_procedure.md` lists different values (lr 1e-5, batch 8) — it
  describes an earlier run (`~/qwen_finetuned`, r=32) and should be corrected.

### 2. Pilot: Qwen3.5-0.8B, risk task
Skipped as a separate step: the four runs are queued directly (Qwen3-0.6B first, per the
agreed order); each run's log shows whether loading/masking/merging worked.
Shake out template, masking, serving and merge issues on one run before doing all of them.
Log the Unsloth "Removed N samples … all labels were -100" line.

### 3. Training runs
New configs (copies of the two base configs, only `model_name` / `output_dir` changed):

| Config | Model | Task |
|--------|-------|------|
| `config_summary_qwen3.5-0.8b.yaml` | Qwen3.5-0.8B | summary |
| `config_risk_qwen3.5-0.8b.yaml` | Qwen3.5-0.8B | risk |
| `config_summary_qwen3-0.6b.yaml` | Qwen3-0.6B | summary |
| `config_risk_qwen3-0.6b.yaml` | Qwen3-0.6B | risk |

Small models on the A40: expected well under an hour per run.

**Done 2026-10-26 16:10** — all four runs finished (7–28 min each), results in `TASK_B11_REPORT.md`.

**Started 2026-10-26 15:08** on the training machine, sequentially, by
`~/b11_runs/run_all.sh` (logs: `~/b11_runs/<config>.log`, progress:
`~/b11_runs/status.txt`). Outputs go to `~/slips-tools/unsloth-scripts/<output_dir>` and
`<output_dir>_merged_16bit`.

### 4. Evaluation

**Revised 2026-10-27 — one judge protocol for both tasks.** The risk judge (`qwen3.5` on e-infra)
is down, so the baselines have to be re-judged anyway. We use that to remove the differences
between the summary and risk judges. New scripts, the old ones are kept unchanged to reproduce
the published numbers (model cards are not updated for now):

| | Old summary judge | Old risk judge | New (both tasks) |
|---|---|---|---|
| Script | `evaluate_summaries.py` | `evaluate_risk.py` | `evaluate_pointwise.py` + `analyze_pointwise.py` |
| Judge model | `gpt-oss-120b` | `qwen3.5` (down) | `gpt-oss-120b` (chosen by the pilot) |
| Answers per call | 5 together, ranked | 5 together, ranked | **1** (pointwise, absolute scores; issue #22) |
| Criteria | one loose 1-10 score | 3 anchored criteria for cause + 3 for risk | anchored criteria for every aspect (#20); risk unchanged; summary: evidence coverage, severity assessment, grouping and conciseness, translation and clarity — matching what the summary prompt asks for (rubric `pointwise-v2`, see below) |
| Summary text judged | summary + behavior analysis (fine-tuned model has none: shown as N/A) | — | summary only |
| Temperature | 0.3 | 0.3 | **0** (#23) |
| DAG in prompt | full | cut at 6000 chars (20/67 incidents cut) | full |

Models scored (answers already saved for all five baselines, no new inference needed):
GPT-4o, GPT-4o-mini, Qwen2.5 1.5B, Qwen2.5 3B, Qwen2.5 1.5B FT; then Qwen3-0.6B and
Qwen3.5-0.8B, fine-tuned and untuned. Because scores are absolute, each new model is just
added to the same results file (`--add`).

Steps:
1. Pilot on 10 incidents with `qwen3.8-flash-next` and `gpt-oss-120b`: parse failures,
   agreement between judges, speed → choose the judge.
2. Judge the five baselines on all 47 / 67 incidents.
3. Inference for the 4 fine-tuned + 2 untuned small models on the A40, copy results to joker,
   judge them.
4. Report with `analyze_pointwise.py`; the published numbers are cited only as history.

Status (2026-10-28 12:42): all four steps done, results in `TASK_B11_REPORT.md`. The 47 / 67
evaluation inputs are committed gzipped (`alert_summary/datasets/standalone_{summary,risk}_eval.json.gz`).

**Revised 2026-10-28 — summary rubric `pointwise-v2`.** The first summary rubric rewarded
untuned models that copy the DAG and its Slips severity labels, and penalized correct
reassessments (e.g. IGMP multicast HIGH → INFO, the prompt's own example). v2 tells the judge
the DAG labels are not ground truth, shows the share of text copied from the DAG, and turns
Clarity into Translation and Clarity. Summary re-judged for all 9 models; cause and risk stay
on `pointwise-v1`. Details in `TASK_B11_REPORT.md`.

Original plan (superseded):
- Serve each merged model with `serve_model.py`, run inference on the 47 / 67 incidents,
  judge with `evaluate_summaries.py` / `evaluate_risk.py`, analyze with
  `analyze_results.py` / `analyze_results_risk.py`.
- Compare against:
  - Qwen2.5-1.5B standalone: summary 19.1% win rate / 4.70 avg; risk 37.3% win rate,
    cause 15.58, risk 10.27;
  - the four usual baselines (GPT-4o, GPT-4o-mini, Qwen2.5 1.5B, Qwen2.5 3B);
  - the **untuned** small model (new lower bound).
- Save the 47/67 evaluation inputs in the repo (gzipped), not `/tmp`.
- **Summary inference prompt:** the published baseline numbers (4.70 avg / 19.1% win) come
  from `finetuned_report_4096_merged_fp16.md`, i.e. the **merged** inference prompt
  (`run_finetuned_inference.py --prompt-format merged`), even though training used the
  separate format. For a like-for-like comparison evaluate the new summary models with
  `--prompt-format merged`; optionally also `separate` (it matches training).

### 5. Quantization and Ollama

Status (2026-10-28 22:25): done, results in `TASK_B11_REPORT.md`. Built with
`quantize_to_ollama_small.sh` (local only, nothing pushed). Found: Qwen3.5 needs `--no-mtp` for
Ollama 0.19; Ollama ignores `max_completion_tokens` (cap via `num_predict` in the Modelfile); the
Modelfile lacked the template's default system prompt; and the standard unsloth QLoRA merge loses part
of the fine-tuning for Qwen3-0.6B — fixed with `merge_dequant.py` (merge into the dequantized 4-bit
base). Recommended at the time: Qwen3.5-0.8B q4_k_m (standard merge) — superseded, see below.

Addendum (2026-10-29 14:51): Qwen3.5-0.8B re-merged with `merge_dequant.py --unsloth` and quantized
(`-dq` tags): no consistent gain, so the standard merge is kept for it. Summary scores now include a
fixed format penalty for unfilled template text (regex in `evaluate_pointwise.py`, applied by
`analyze_pointwise.py`; #31). The recommendation is unchanged.

Addendum (2026-10-30): Qwen2.5-1.5B quantized and judged the same way (standard and dq merge) for a
like-for-like comparison: the dq merge is neutral for it too; Qwen3.5-0.8B ≈ Qwen2.5-1.5B. Decision
(2026-11-02): all models are built with `merge_dequant.py` (required for Qwen3-0.6B, neutral for the
others), so the dq builds are the reference from here on.

Original plan:
- GGUF q4_k_m / q5_k_m / q8_0 via a parameterized copy of `publish_to_ollama_unified.sh`
  (HF repo and Ollama name are hardcoded today).
- Check llama.cpp supports the architecture: Qwen3.5 uses a newer hybrid-attention design;
  the local `~/.unsloth/llama.cpp` may need updating.
- Set `PARAMETER num_ctx` in the Modelfile (see `TRAINING_TRUNCATION_ISSUE.md`).
- Evaluate each quant the same way as in B9.

### 6. Raspberry Pi 5 performance

**Done 2026-11-02 – 2026-11-03**, results in `TASK_B11_REPORT.md`. New scripts in `rpi_bench/`
instead of `benchmark_models/` (real eval prompts, Ollama's own timings, temperature/throttling).
All 18 dq quants (3 models × 2 tasks × 3 quants), 5 median incidents per task, in Ollama 0.19 and
llama.cpp with identical prompts and settings, plus llama-bench for context length / flash attention.
Pi 5 reached via `ssh rpi` (gateway `labsin-gw`).

- Per incident (summary + cause + risk): Qwen3.5-0.8B 2.2–2.5 min with llama.cpp, 5.2–6.0 min with
  Ollama; Qwen3-0.6B 2.6–3.1 / 8.0–8.7 min; Qwen2.5-1.5B 3.7–5.0 / 7.5–8.9 min. Peak RAM ≤ 4 GB.
- Flash attention slows generation on the Pi's CPU; use `-fa off` with llama.cpp.

Original plan: with `benchmark_models/`: tokens/s, time to first token, RAM, total time per incident
(summary + cause + risk), for each small model and quant vs Qwen2.5-1.5B. This is the
core evidence for the "lightweight" claim. Needs access to a Pi 5.

### 7. Deliverables

**Recommendation (2026-11-04):** Qwen3.5-0.8B, dq merge, q4_k_m or q8_0, served with llama.cpp
(`-fa off`) on the Pi, with cooling. Details in `TASK_B11_REPORT.md`.

| Deliverable | Status |
|---|---|
| HF models `stratosphere/qwen3.5-0.8b-slips-immune-summarization` / `-risk` (BF16 + GGUF q4_k_m / q5_k_m / q8_0, model cards) | **Done 2026-11-04** |
| Ollama models with all quant tags | Not done — decided 2026-11-04 to publish the 0.8B on HF only (GGUF + llama.cpp) |
| Qwen2.5-1.5B Ollama tags fixed (default `SYSTEM`, `num_ctx`, `num_predict`; #29) | **Done 2026-11-04** (summarization + risk; unified unchanged) |
| Qwen2.5-1.5B HF cards updated (exact prompts, system prompt, pointwise scores, Pi speed) | **Done 2026-11-04** (unified card unchanged) |
| `TASK_B11_REPORT.md` (dated entries) | **Done** (Pi benchmark and recommendation added 2026-11-04) |
| `TASK_B11_REPORT_nlnet.md` | Not started |
| Docs pages in StratosphereLinuxIPS (procedure, results, RPi performance) linked from `Immune.md` | Not started |

Original list:
- HF models, e.g. `stratosphere/qwen3.5-0.8b-slips-immune-summary` / `-risk`
- Ollama models with all quant tags
- Docs pages in StratosphereLinuxIPS (procedure, results, RPi performance) linked from `Immune.md`
- `TASK_B11_REPORT.md` (dated entries) and `TASK_B11_REPORT_nlnet.md`

---

## Known Limitations Carried Over

Kept on purpose so the comparison with Qwen2.5-1.5B is like-for-like:

- **Truncation:** ~31% of training records are dropped by the 4096-token cutoff
  (`TRAINING_TRUNCATION_ISSUE.md`). Different tokenizers count digits differently, so each
  new model may drop a different number of records — record the drop count per run and
  report it alongside the results.
- **Summary targets with code fences:** ~1/3 of summary training answers are wrapped in
  ```` ```plaintext ```` (`SUMMARY_PROMPT_MISMATCH_ISSUE.md`). Same for the baseline, so the
  comparison stays fair.
- **Published summary prompt:** use the training prompt (system prompt + raw DAG) in the
  new model cards, not the one in the current unified docs.

---

## Open Decisions

1. ~~Model set~~ — Qwen3.5-0.8B + Qwen3-0.6B (LFM / Gemma not included).
2. ~~Raspberry Pi 5 access~~ — Pi 5 at the lab (`ssh rpi`).
3. Whether the corrected pipeline (token-aware truncation, fair new evaluation set) is done
   later as a follow-up, or folded into B11. **Still open.**

---

## Status (2026-11-04)

Done: steps 1–6, the HF publication of the 0.8B models, the Qwen2.5-1.5B Ollama / card fixes, the
B11 report.

Remaining:
- [ ] Back up the LoRA adapters from the training machine before it is released (B11 Qwen3 / Qwen3.5
      0.68 GB, Qwen2.5 summary / risk 0.59 GB, unified v2 / v3 1.15 GB; final weights only). Joker has
      ~2.5 GB free — target the Pi or private HF repos.
- [ ] `TASK_B11_REPORT_nlnet.md`.
- [ ] StratosphereLinuxIPS docs pages (procedure, results, RPi performance) linked from `Immune.md`.
- [ ] GitHub issues: #29 (standalone 1.5B tags fixed, unified still open), #30 (dq neutral for
      Qwen2.5-1.5B and Qwen3.5-0.8B, required for Qwen3-0.6B).
- [ ] Commit the uncommitted B11 files (`rpi_bench/`, `evaluate_pointwise.py`, `analyze_pointwise.py`,
      `merge_dequant.py`, `TASK_B11_REPORT.md`, this plan).
- [ ] Correct `finetuning_summarization_procedure.md` (lists lr 1e-5 / batch 8 from an earlier run; see
      step 1).
- [ ] Optional: end-to-end Pi times with `-fa off`; judge the llama.cpp answers; Qwen3.5 MTP head for
      speculative decoding; unified Qwen2.5-1.5B card / Ollama tags (same prompt and system-prompt issues).

---

## Related Documents

- `EVAL_DATA_LEAKAGE_ISSUE.md` — unified model evaluated on incidents it trained on
- `TRAINING_TRUNCATION_ISSUE.md` — 31% of records dropped by the 4096-token cutoff
- `SUMMARY_PROMPT_MISMATCH_ISSUE.md` — documented summary prompt ≠ training prompt
- `TASK_B9_REPORT.md` — unified model work this builds on
