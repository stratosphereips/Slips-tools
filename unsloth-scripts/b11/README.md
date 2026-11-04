# B11 run scripts

Scripts used on the training machine (`jovyan@jupyter-catancar--nlnet.dyn.cloud.e-infra.cz`) for task B11,
kept for reference. Paths inside point to that machine (`~/slips-tools`, `~/venvs/unsloth`, `~/b11_eval`,
`~/b11_runs`, `~/ollama019`); adjust them before reusing. Results are described in `../TASK_B11_REPORT.md`.

| Script | Purpose |
|--------|---------|
| `run_all.sh` | Runs the four B11 trainings in sequence (`train_small.py` with the `config_{summary,risk}_qwen{3-0.6b,3.5-0.8b}.yaml` configs) |
| `run_b11_inference.sh` | Serves each fine-tuned and untuned small model in NF4 (`serve_model_small.py`) and runs the baseline inference scripts on the 47 / 67 eval incidents |
| `run_q25_quant.sh` | Qwen2.5-1.5B summary / risk: standard and dequantized merge (`merge_dequant.py`), GGUF quantization, Ollama inference |
| `quantize_q25.sh` | Copy of `quantize_to_ollama_small.sh` with the training machine's paths, called by `run_q25_quant.sh` |
| `precision_check.py` | Compares NF4 / fp16 / bf16 inference of a merged model (the dequantized-merge finding, #30) |
| `probe_serve.py`, `probe_q35.py` | Load and inspect the Qwen3 / Qwen3.5 checkpoints (chat template, MTP head, vision weights) |
| `hf_load_test.py` | Loads a published merged model with plain Transformers and generates one answer |

Training data: `../train_dataset.json.gz` / `../eval_dataset.json.gz` (summary, 461 / 52 records) and
`risk_combined_{train,eval}_dataset.json` (risk, 1328 / 148; in `.attic/datasets/`).
