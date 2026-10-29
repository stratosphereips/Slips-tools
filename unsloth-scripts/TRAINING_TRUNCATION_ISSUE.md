# Issue: ~31% of Training Records Silently Dropped by Truncation

**Date found:** 2026-10-26 (smoke test of the rebuilt training environment)  
**Status:** Open — not yet fixed  
**Affects:** Unified v1/v2/v3 and the standalone risk model (confirmed); standalone summarization model (not yet checked)  
**Must be fixed before:** Task B11 training

---

## Summary

Training truncates every record at `max_seq_length: 4096` tokens. When the answer
(assistant turn) starts after token 4096, the whole answer is cut off, all labels become
`-100` after response-only masking, and the record contributes nothing to training.

For the unified v2 dataset this happens to **678 of 2195 records (31%)**, and to **82 of
225** eval records. The dropped records are the longest ones — the most complex
incidents.

The newest Unsloth (2026.10.8) reports it explicitly:

```
Unsloth: Removed 678 out of 2195 samples from train_dataset where all labels were -100
(no response marker found, usually truncation). This prevents NaN loss during training.
Unsloth: Removed 82 out of 225 samples from eval_dataset ...
```

The Unsloth versions used for B7/B9 did not print this, so it went unnoticed.

---

## Evidence

### Per-task breakdown (unified v2 dataset, real Qwen tokenizer + training chat template)

| Task | Records | Median tokens | Max tokens | Over 4096 | Answer starts after token 4096 (dropped) |
|------|---------|---------------|------------|-----------|------------------------------------------|
| summary | 675 | 2384 | 14226 | 219 | 208 |
| cause | 675 | 2091 | 13288 | 210 | 204 |
| risk | 675 | 1978 | 13169 | 205 | 204 |
| risk-only extras (no `task` field) | 170 | 2391 | 13184 | 64 | 62 |
| **Total** | **2195** | | | **698** | **678** |

The response marker `<|im_start|>assistant\n` is present in every formatted record; the
problem is purely length. It is not task-specific. About 20 more records keep their marker
but have the answer itself cut off before its end.

### The published models were affected too

Step counts read from the saved `trainer_state.json` files on the training machine
(effective batch size 16):

| Model | Saved max_steps | Epochs | Records actually trained per epoch | Records in dataset |
|-------|-----------------|--------|------------------------------------|--------------------|
| Unified v1 | 356 | 4 | ~1,424 | 2,025 |
| **Unified v2 (published)** | 190 | 2 | ~1,520 | 2,195 |
| Unified v3 | 322 | 2 | ~2,576 | 3,715 |
| **Standalone risk (published)** | 171 | 3 | ~912 | 1,328 |

The v2 config itself expected "~274 optimizer steps" for 2 epochs; it ran 190.

---

## Root Cause

The dataset scripts limit DAGs to 3500 "tokens", but they count tokens as
**whitespace-separated words**, not real tokenizer tokens:

```python
# alert_summary/select_best_responses_unified.py:189 (same in augment_unified_with_risk.py:115)
def truncate_dag(dag, max_tokens):
    if not max_tokens or len(dag.split()) <= max_tokens: ...
        line_tokens = len(line.split())
```

DAG text is full of IPs, ports, timestamps and punctuation, which split into many more
Qwen tokens than words. A DAG of 3500 words can be well over 10,000 real tokens. On top of
the DAG come the instructions (the summary system prompt alone is ~500 tokens), the
metadata block, and the answer.

The inference scripts use a similar estimate to skip long inputs
(`len(dag.split()) * 1.3 <= max_input_tokens`), so incidents admitted at inference can
also exceed the model's real context.

---

## Consequences

- The published unified v2 and standalone risk models trained on ~69% of their data.
- The missing 31% are systematically the **complex incidents**, which likely explains
  much of the weakness on incidents with ≥2000 events reported for every model.
- Training eval loss was computed on 143 of 225 records.
- The `dag_truncated` flag and the `[truncated: showing first ~3500 tokens of full DAG]`
  marker are misleading — they refer to words, not tokens.

---

## Files Involved

| File | Role |
|------|------|
| `alert_summary/select_best_responses_unified.py` (`truncate_dag`, line 189) | Word-based DAG truncation for unified dataset |
| `unsloth-scripts/augment_unified_with_risk.py` (`truncate_dag`, line 115) | Same, for the 85 risk-only extras |
| `unsloth-scripts/select_best_responses.py`, `select_best_responses_risk.py` | Standalone pipelines — check their truncation the same way |
| `unsloth-scripts/train_qwen.py` | `max_seq_length` truncation + `train_on_responses_only` masking |
| `unsloth-scripts/config_unified_4096_20gb_v2.yaml` | `max_seq_length: 4096` |
| `unsloth-scripts/run_finetuned_inference.py`, `run_finetuned_inference_risk.py` | Word-count×1.3 input-length estimate |
| Remote: `~/slips-tools/unsloth-scripts/qwen_*_finetuned*/checkpoint-*/trainer_state.json` | Step-count evidence |
| Remote: `~/smoke_test/train.log`, `~/smoke_test/diag_marker.py` | Smoke-test log and per-task diagnostic |

---

## Worked Example

Qwen tokenizes every digit separately, so DAG text averages **~3.3 real tokens per word**
(range 2.5–4.9 across records). One DAG line:

```
- Horizontal port scan to port  80/TCP. From 192.168.1.113 to 230 unique destination IPs. Total packets sent: 235. ...
```

25 words → 59 tokens; the IP `192.168.1.113` alone is 11 tokens
(`'1','9','2','.','1','6','8','.','1','.','1','1','3'`).

**Example 1 — DAG under the 3500-word limit, never truncated, still dropped**

| | |
|---|---|
| User message (instructions + DAG) | 1,238 words → 4,068 tokens |
| Answer starts at | token 4,097 (one past the 4,096 window) |
| Answer (209 tokens) | entirely cut → record teaches nothing |

**Example 2 — DAG cut to 3500 words, still dropped**

| | |
|---|---|
| User message | 3,683 words → 12,698 tokens |
| Answer starts at | token 12,727 (3× past the window) |

Of the 678 dropped records, **557 (82%) were never truncated** (under 3500 words, but too
long in real tokens), and **all 121 truncated ones are still ~11,900–13,000 tokens**, so
every truncated record is dropped. To fit 4096 tokens with instructions (~100–500) and
answer (up to ~500), the DAG budget is ~3,000 real tokens ≈ 900–1,000 words — but the
tokens-per-word ratio varies too much for any fixed word limit to be reliable.

---

## Measurements of Candidate Fixes

Records (of 2195) whose answer fits, measured with the real tokenizer and training chat
template (remote: `~/smoke_test/diag_compact.py`). "Drop" removes whole event groups
(bullet line + detail lines) of that severity:

| DAG treatment | Fit in 4096 | Fit in 8192 |
|---------------|-------------|-------------|
| As is (current) | 1,517 (69%) | 1,810 (82%) |
| Drop INFO groups | 1,601 (73%) | 1,956 |
| Drop INFO + LOW groups | **2,120 (97%)** | 2,139 |

- Raising the context to 8192 alone reaches only 82%, and doesn't help the Raspberry Pi,
  which still has to work within ~4096 tokens.
- Low-severity detail lines are most of the bulk; removing them fits almost everything.

---

## Proposed Fix (not implemented yet)

### 1. Severity-aware compaction — shared `compact_dag()` function
- Keep the header (incident, IP, timeline, threat level, event count) and the severity
  breakdown.
- Keep every CRITICAL / HIGH / MEDIUM group in full.
- For LOW / INFO groups keep only the bullet line (time range, count, short description)
  and drop the per-event detail lines below it.
- Append a truthful note, e.g. `[compacted: N low/info detail lines omitted]`.

This is gentler than the "drop groups" measurement, so it should fit somewhat fewer than
97% — measure it before adopting.

### 2. Token-aware budget
- Count with the model's tokenizer, never words.
- Budget = `max_seq_length − instruction tokens − max answer tokens − margin`.
- If still over budget after compaction, remove whole lines from the lowest severity
  upward — never cut from the top.

### 3. One function everywhere
Use the same `compact_dag()` in:
- training-data builders (`select_best_responses_unified.py`, `augment_unified_with_risk.py`,
  and the standalone `select_best_responses*.py`);
- inference/eval scripts (replace the `words × 1.3` estimate);
- Slips itself, before calling the model on the Pi.

Otherwise the model is trained on one input shape and deployed on another.

### 4. Pre-training guard
Format every record exactly as the trainer does and fail if any answer starts beyond
`max_seq_length` (or if any answer is cut before its end).

### Caveat — training targets
The baseline answers used as targets were written from the **full** DAG. Summary targets
list INFO/LOW events; if their details disappear from the input, the model learns to
mention things it cannot see (trained hallucination). Keeping the bullet line (step 1)
mostly avoids this. Cause/risk targets focus on high-severity evidence and are much less
affected. The fully clean option is to regenerate baseline answers from the compacted DAG
— same API cost as building the fair evaluation set (see `EVAL_DATA_LEAKAGE_ISSUE.md`),
so the two can be done together.

### Suggested order for B11
1. Implement `compact_dag()` + token budget + pre-training guard.
2. Measure fit with the "keep the bullet" variant.
3. Rebuild the training data with it.
4. Build the fair evaluation set from new incidents with the same function.
5. Train the small model and retrain the 1.5B unified on the corrected data, so they can
   be compared fairly.

---

## Open Questions

- Standalone summarization model: not checked yet (its `trainer_state.json` and
  `select_best_responses.py` truncation need the same verification).
- Ollama Modelfiles produced by the publish scripts do not set `PARAMETER num_ctx`. If
  the Ollama default context is smaller than the prompt, GGUF evaluations may have
  silently truncated inputs. Verify against the Ollama version used for the quantization
  evaluations.
