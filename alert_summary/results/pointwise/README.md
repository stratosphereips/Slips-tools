# Pointwise LLM-as-Judge Results

Judge results behind `unsloth-scripts/MODEL_EVALUATION_REPORT.md`: every answer of every evaluated model,
scored on its own by the judge `gpt-oss-120b` (`evaluate_pointwise.py`), and the reports computed from
them (`analyze_pointwise.py`).

## Raw judgments

| File | Records | Content |
|------|---------|---------|
| `summary_gpt-oss-120b.jsonl.gz` | 2,350 | Summary judgments, 47 incidents |
| `risk_gpt-oss-120b.jsonl.gz` | 4,422 | Cause and risk judgments, 67 incidents |

One JSON object per judgment: `incident_id`, `category`, `event_count`, `threat_level`, `model`, `aspect`
(`summary`, `cause` or `risk`), `judge`, `rubric` (`pointwise-v1` or `pointwise-v2`), `scores` (one score
per criterion), `total`, `justification` (the judge's explanation), `latency_s`, `timestamp`, and for
summaries `template_leftovers` / `template_event_lines` (used by the format penalty).

The files keep every run, including the superseded summary rubric `pointwise-v1`. `analyze_pointwise.py`
selects one rubric (`--rubric`) and refuses to mix versions. Decompress before use:

```bash
gunzip -k summary_gpt-oss-120b.jsonl.gz risk_gpt-oss-120b.jsonl.gz
python3 ../../analyze_pointwise.py --help
```

The answers that were judged are in the standalone eval sets (`alert_summary/datasets/standalone_*_eval.json.gz`,
reference and Qwen2.5-1.5B models) and in the Hugging Face dataset
[stratosphere/immune-small-models-eval](https://huggingface.co/datasets/stratosphere/immune-small-models-eval)
(small models, quantized and BF16 runs).

## Reports

| File | Content |
|------|---------|
| `summary_baselines_report.md`, `risk_baselines_report.md` | Reference models only (summary rubric v1) |
| `summary_baselines_v2_report.md` | Reference models, summary rubric v2 |
| `summary_b11_report.md` | All 9 models, summary rubric v1 (superseded) |
| `summary_b11_v2_report.md`, `risk_b11_report.md` | All 9 models, NF4 (summary rubric v2) |
| `summary_b11_quant_report.md`, `risk_b11_quant_report.md` | GGUF quantized models (q4_k_m, q5_k_m, q8_0), both merges, with the reference and NF4 models (27 models) |
| `summary_b11_quant_nosys_report.md`, `risk_b11_quant_nosys_report.md` | GGUF models without the default system prompt (control run) |

The BF16 (full precision) summary results have no separate report: they are in `summary_gpt-oss-120b.jsonl.gz`
as `... FT dq bf16` and `... FT bf16 (standard merge)`.

"b11" in the file names is the internal name of the small-model work (NLnet task 37 / B10).
