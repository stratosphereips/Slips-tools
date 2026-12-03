# Issue: Published Summary Prompt Doesn't Match the Training Prompt

**Date found:** 2026-10-26  
**Status:** Open — not yet fixed  
**Affects:** Usage instructions for `stratosphere/qwen2.5-1.5b-slips-immune-unified` (model card + Ollama README)  
**Does not affect:** Evaluation results (inference scripts use the training prompt); cause and risk prompts (they match)

---

## Summary

The unified model was trained on the summarization task with a **system prompt + raw DAG**
format that produces a `=====` header followed by timestamped, severity-tagged bullets.
The model card and Ollama README document a **different** "Task S" prompt (single user
message with `INCIDENT METADATA` / `SECURITY EVIDENCE` and a `**Summary:** /
**Key Events:** / **Threat Assessment:**` structure) that the model never saw in
training. Users following the published instructions will get out-of-distribution
behavior on summarization.

---

## What the Model Was Trained On (Task S)

From `unified_train_dataset_augmented.json` (summary records) — roles
`[system, user, assistant]`:

- **System:** "You are a security analyst. Your task is to translate technical security
  events into clear, concise, human-readable summaries and assess their severity …"
  with an OUTPUT FORMAT block:

  ```
  ============================================================
  Incident: <incident_id>
  Source IP: <source_ip> | Timewindow: <timewindow>
  Timeline: <start> to <end>
  Threat Level: <threat_level> | Events: <count>

  • HH:MM-HH:MM - [Your clear grouped summary] [YOUR_ASSESSED_SEVERITY]
  • HH:MM - [Your clear summary] [YOUR_ASSESSED_SEVERITY]

  Total Evidence: <count> events
  Severity breakdown: [...]
  ```
- **User:** the raw `dag_analysis` text only.
- **Assistant:** the best-scored summary in that `=====` format.

The evaluation inference script uses the same prompt:
`run_finetuned_inference.py` → `SYSTEM_PROMPT` (line 22), `--prompt-format separate`
(default).

## What the Docs Say (Task S)

`MODEL_CARD_unified.md` and `README_ollama_unified.md`:

```
You are a cybersecurity analyst. Analyze the following network security incident and
provide a concise summary suitable for a security operations report.

INCIDENT METADATA: ...
SECURITY EVIDENCE: {dag_analysis}
...
**Summary:** ...
**Key Events:** ...
**Threat Assessment:** ...
```

Cause (Task A) and risk (Task B) prompts in the docs do match the training prompts
(single user message with `INCIDENT METADATA`, same output structures). The docs omit the
trailing "Guidelines" block of the training prompts — minor, but worth aligning.

---

## Training Data Quality Note

Of the 675 summary answers used as training targets:

| Opening | Count |
|---------|-------|
| `=====` header (expected) | 437 |
| Wrapped in ```` ```plaintext ```` fence | 214 |
| Other fence variants (```` ``` ```` + header) | ~15 |

About a third of the targets wrap the summary in a Markdown code fence, so the model
learns to emit fences too (the "markdown fences" regression already reported in the
summarization readability analysis). Stripping fences from targets in
`select_best_responses_unified.py` would fix it at the source.

---

## Files Involved

| File | Role |
|------|------|
| `unsloth-scripts/MODEL_CARD_unified.md` (Task S section) | Wrong prompt — published on HF as `README.md` |
| `unsloth-scripts/README_ollama_unified.md` (Task S section) | Wrong prompt — copied into `gguf_unified_*/README.md` |
| `unsloth-scripts/run_finetuned_inference.py` (`SYSTEM_PROMPT`, line 22) | Correct prompt (matches training) |
| `alert_summary/select_best_responses_unified.py` | Builds the summary training records (system prompt + targets) |
| StratosphereLinuxIPS `docs/immune/finetuning_unified_procedure.md` | Task table describes the summary output as "Summary + Key Events + Threat Assessment" |

The standalone summarization model's Ollama README (`OLLAMA_README.md`) should be checked
the same way.

---

## Possible Approaches

1. **Fix the docs (quick):** replace the Task S prompt in the model card, Ollama README
   and the procedure doc with the actual system prompt + raw-DAG user message, and show
   the `=====` output format. Re-upload the HF card; re-push the Ollama README.
2. **Clean the targets (for B11 and any retraining):** strip Markdown fences from summary
   answers when building the training records.
3. **Unify the prompt style (optional, larger change):** if the
   `Summary / Key Events / Threat Assessment` format is what Slips actually wants, change
   the training data (and regenerate baseline answers) to that format — a dataset change,
   not a doc fix.
