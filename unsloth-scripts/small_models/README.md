# Small-model run scripts (Qwen3-0.6B, Qwen3.5-0.8B)

Scripts used on the training machine (`jovyan@jupyter-catancar--nlnet.dyn.cloud.e-infra.cz`) to fine-tune,
export and evaluate the small models, kept for reference. Paths inside point to that machine (`~/slips-tools`,
`~/venvs/unsloth`, `~/b11_eval`, `~/b11_runs`, `~/ollama019`); adjust them before reusing.

Reports:
- [`../SMALL_MODELS_FINETUNING.md`](../SMALL_MODELS_FINETUNING.md): training, merge, export and published models (NLnet task 37)
- [`../MODEL_EVALUATION_REPORT.md`](../MODEL_EVALUATION_REPORT.md): evaluation of the fine-tuned and quantized models (NLnet task B10)

| Script | Purpose | Report |
|--------|---------|--------|
| `run_all.sh` | Runs the four trainings in sequence (`train_small.py` with the `config_{summary,risk}_qwen{3-0.6b,3.5-0.8b}.yaml` configs) | Fine-tuning |
| `probe_serve.py`, `probe_q35.py` | Load and inspect the Qwen3 / Qwen3.5 checkpoints (chat template, MTP head, vision weights) | Fine-tuning |
| `precision_check.py` | Compares NF4 / fp16 / bf16 inference of a merged model (the dequantized-merge finding, #30) | Fine-tuning |
| `hf_load_test.py` | Loads a published merged model with plain Transformers and generates one answer | Fine-tuning |
| `run_inference.sh` | Serves each fine-tuned and untuned small model in NF4 (`serve_model_small.py`) and runs the baseline inference scripts on the 47 / 67 eval incidents | Evaluation |
| `run_q25_quant.sh` | Qwen2.5-1.5B summary / risk: standard and dequantized merge (`merge_dequant.py`), GGUF quantization, Ollama inference | Evaluation |
| `quantize_q25.sh` | Copy of `quantize_to_ollama_small.sh` with the training machine's paths, called by `run_q25_quant.sh` | Evaluation |

Training data: `../train_dataset.json.gz` / `../eval_dataset.json.gz` (summary, 461 / 52 records) and
`risk_combined_{train,eval}_dataset.json` (risk, 1328 / 148; in `.attic/datasets/`).
