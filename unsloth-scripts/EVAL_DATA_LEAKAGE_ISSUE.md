# Issue: Train/Eval Overlap in the Unified Model Comparison

**Date found:** 2026-10-26  
**Status:** Open — not yet fixed  
**Affects:** Task B9 (unified model), and Task B11 if the same eval sets are reused  
**Does not affect:** The standalone summarization and risk models' own results

---

## Summary

The unified model (`stratosphere/qwen2.5-1.5b-slips-immune-unified`, v2) was compared
against the two standalone models using the standalone models' eval sets (47 summary
incidents, 67 risk incidents). Almost all of those incidents are in the unified model's
**training** set:

| Eval set | Incidents | Also in unified training set | Truly held out |
|----------|-----------|------------------------------|----------------|
| Standalone summary eval | 47 | **46** (44 with their summary answer, 2 with cause+risk records) | 1 |
| Standalone risk eval | 67 | **60** (with their cause and risk answers) | 7 |

The unified model saw a training answer for nearly every incident it was evaluated on in
the "fair comparison", so those scores are not held-out results and are likely inflated.
The overlap was not detected because the B9 report only checked eval sets against each
other ("the two standalone eval sets share only 2 incidents with the unified eval set"),
never eval sets against the unified training set.

---

## How It Happened

The three models were built from three independent 90/10 splits, each with
`random_state=42` but over a **different population of incidents**:

| Model | Source | Filter script | Train | Eval |
|-------|--------|---------------|-------|------|
| Summarization (B6) | `summarization_dataset_v3` (532) | `filter_dataset.py` | 461 | 52 → 47 after the 4096-token input limit |
| Risk (B7) | `risk_dataset_v2` (826) | `filter_dataset_risk.py` | 664 | 74 → 67 after the 4096-token input limit |
| Unified (B9) | intersection of summary v4 + risk v2 (802) | `filter_dataset_unified.py` | 675 (+85 risk-only extras = 760) | 75 → 68 after the 4096-token input limit |

Because the unified split was drawn over a different set, incidents that the standalone
models held out mostly ended up in the unified train split. The 85 augmentation extras
come from `risk_filtered_train.json`, so they don't leak risk eval incidents, but two of
them overlap the summary eval set.

The leakage runs in both directions:

| Check | Overlap |
|-------|---------|
| Standalone summary eval (47) ∩ unified train | 46 |
| Standalone risk eval (67) ∩ unified train | 60 |
| Unified eval (75) ∩ standalone summary train | 39 |
| Unified eval (75) ∩ standalone risk train | 68 |
| Standalone risk eval (74) ∩ standalone risk train | 0 (standalone is clean) |

So no existing eval set is held out for **all three** models at once. Incidents that
appear in some eval set and in **no** training set: **6** in total, too few for a
comparison.

---

## What Is and Isn't Valid

**Valid (clean held-out results):**
- Standalone summarization model on its own 47 incidents (19.1% win rate).
- Standalone risk model on its own 67 incidents (35.8% win rate) and its quantization study.
- Unified v1, v2, v3 on the unified eval split (68 incidents). For v2: summary 17.6% win
  rate (from the B9 report); the risk judge output exists but was never analyzed.

**Not valid as held-out results (overlap with unified training):**
- Unified v2 vs standalone comparison: summary 17.0% / avg 5.20, risk 23.9% / cause 18.30.
- The v3 vs v2 verdict based on the standalone sets (−6.4pp / −13.5pp). On the clean
  unified split v3 was actually better on summary (20.6% vs 17.6%), so the v3 rejection
  should be re-checked.
- The entire unified quantization study (q4_k_m / q5_k_m / q8_0 vs NF4 baseline). The
  relative pattern between quants is probably still meaningful (all variants share the
  same advantage), but the absolute numbers are not.

The main qualitative conclusion — the unified model is weaker than the standalone risk
model on cause/risk — probably holds, since the unified model scored lower even with the
advantage.

---

## Files Involved

### Eval inputs (were in `/tmp`, now lost; rebuilt in the session scratchpad)
| File | Built from | Incidents |
|------|------------|-----------|
| `/tmp/standalone_summary_eval_input.json` | copy of `unsloth-scripts/eval_results/summary/finetuned_eval_results_4096_merged_fp16.json` | 47 |
| `/tmp/standalone_risk_eval_input.json` | `alert_summary/datasets/risk_dataset_v2.json` filtered to the IDs in `unsloth-scripts/eval_results/risk/risk_finetuned_eval_results.json` | 67 |

These are exactly `filtered_eval.json` (52) and `risk_filtered_eval.json` (74) after the
inference scripts' 4096-token input skip (`len(dag.split()) * 1.3 <= 4096`).

### Train/eval splits used for the overlap check
| File | Tracked in git? |
|------|-----------------|
| `unsloth-scripts/.attic/datasets/filtered_train.json` / `filtered_eval.json` | No (`.attic/` is gitignored) |
| `unsloth-scripts/.attic/datasets/risk_filtered_train.json` / `risk_filtered_eval.json` | No |
| `alert_summary/datasets/unified_filtered_train.json` / `unified_filtered_eval.json` | Yes, as `.gz` |
| `unsloth-scripts/unified_train_dataset_augmented.json` (has `incident_id`, 760 incidents) | Yes, as `.gz` |

### Affected results (in `alert_summary/results/` and `unsloth-scripts/`, not tracked)
- `unified_v2_vs_standalone_{summary,risk}_results.json`, `finetuned_unified_v2_vs_standalone_{summary,risk}_results.json`
- `unified_v3_vs_standalone_{summary,risk}_*`
- `unified_quant_q{4km,5km,8}_{summary,risk}_*`, `unified_quantization_comparison.md`

### Clean results not yet analyzed
- `alert_summary/results/unified_v2_finetuned_{summary,risk}_results.json` (unified eval, 68 incidents) — no report/CSV generated yet.

### Published material repeating the affected numbers
- StratosphereLinuxIPS `docs/immune/finetuning_unified_results.md` — comparison vs standalone and "Key Findings"
- StratosphereLinuxIPS `docs/immune/finetuning_quantization.md` — "Unified Model Quantization" section
- StratosphereLinuxIPS `docs/immune/finetuning_unified_procedure.md` — "Training History Notes" (v3 verdict)
- HF model card `stratosphere/qwen2.5-1.5b-slips-immune-unified` (`MODEL_CARD_unified.md`)
- Ollama README (`README_ollama_unified.md`)
- `TASK_B9_REPORT.md` (sections "v2 Model Evaluation — Fair Comparison", "v3 Model Evaluation", "Quantization Evaluation")
- `TASK_B9_REPORT_nlnet.md`

---

## Possible Approaches

### 1. Report clean unified numbers now (cheap, no new inference)
Run `analyze_results.py` / `analyze_results_risk.py` on the existing
`unified_v2_finetuned_{summary,risk}_results.json` (unified eval, 68 incidents). This gives
held-out v2 numbers immediately. Limitation: it does **not** give a fair comparison with
the standalone models, which trained on most of these incidents (39 and 68 overlaps).

### 2. Use a clean intersection of existing eval sets (not viable)
Only 6 incidents are outside every training set. Too small.

### 3. Build a new held-out set from fresh incidents (fair, no retraining)
Sample new incidents never used in any dataset (`sample_dataset.sh` →
`generate_dag_analysis.sh`), generate the GPT-4o / GPT-4o-mini / Qwen baseline answers for
both workflows, then evaluate all models (standalone, unified, quants, and later the B11
model) on it. Fair for every existing model without retraining. Cost: new baseline
generation (API calls) plus judge runs.

### 4. One global held-out split and retrain (cleanest long term)
Define a single eval set first, over all incidents from both source datasets, and exclude
it from every training set. Retrain the affected models on the new splits. Most expensive
(up to three retrains), but gives one consistent eval set for all future work.

### Recommendation
- Now: approach 1, so the docs can carry correct held-out numbers for v2, with the
  standalone comparison marked as not held-out.
- For B11: since the small model is trained anyway, define the global held-out set
  (approach 4) or a fresh set (approach 3) **before** training, and evaluate the B11
  model, the unified 1.5B and the standalone models on it.
- Then correct the published docs, model card, Ollama README and B9 reports.

---

## Prevention

- Add an overlap check script that, given the train file(s) and eval file of each model
  being compared, fails if any eval `incident_id` appears in any training set. Run it
  before every comparison.
- Store eval inputs in the repo (gzipped, like the other datasets) instead of `/tmp`.
- Keep the standalone splits (`filtered_*`, `risk_filtered_*`) in the repo as `.gz` so the
  check is reproducible; today they only exist in the gitignored `.attic/`.
