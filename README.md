# Slips-tools

Tools and experiments around [Slips](https://github.com/stratosphereips/StratosphereLinuxIPS), the open-source
network intrusion prevention system of the [Stratosphere Laboratory](https://www.stratosphereips.org/) (CTU in Prague).

Most of this repository is about **small language models that explain Slips alerts**: building the datasets, fine-tuning
the models, evaluating them with an LLM judge, and running them next to Slips on a Raspberry Pi 5. The current model,
a fine-tuned Qwen3.5-0.8B, writes a summary of an incident, or its likely cause and risk, in about a minute on a
Raspberry Pi 5, with the same quality as our earlier 1.5B model at half the size.

## Start here

| If you want to… | Go to |
|---|---|
| Use the models | [Hugging Face models](#published-models-and-datasets) and the [deployment guide](https://stratospherelinuxips.readthedocs.io/en/develop/immune/finetuning_deployment.html) (Raspberry Pi 5, llama.cpp or Ollama, connection to Slips) |
| Read the story | Blog: [Summarizing security alerts on a Raspberry Pi, part 1](https://www.stratosphereips.org/blog/2026/11/29/summarizing-security-alerts-on-a-raspberry-pi-part-1) and [part 2](https://www.stratosphereips.org/blog/2026/11/29/summarizing-security-alerts-on-a-raspberry-pi-part-2) |
| See how the models were trained | [`unsloth-scripts/SMALL_MODELS_FINETUNING.md`](unsloth-scripts/SMALL_MODELS_FINETUNING.md) |
| See how well they work | [`unsloth-scripts/MODEL_EVALUATION_REPORT.md`](unsloth-scripts/MODEL_EVALUATION_REPORT.md) |
| Browse all the documentation | [Slips Immune documentation](https://stratospherelinuxips.readthedocs.io/en/develop/immune/Immune.html), section *Datasets & LLM Training* |

## Published models and datasets

| | Hugging Face | Task |
|---|---|---|
| Model | [stratosphere/qwen3.5-0.8b-slips-immune-summarization](https://huggingface.co/stratosphere/qwen3.5-0.8b-slips-immune-summarization) | Incident summary (recommended) |
| Model | [stratosphere/qwen3.5-0.8b-slips-immune-risk](https://huggingface.co/stratosphere/qwen3.5-0.8b-slips-immune-risk) | Cause and risk analysis (recommended) |
| Model | [stratosphere/qwen2.5-1.5b-slips-immune-summarization](https://huggingface.co/stratosphere/qwen2.5-1.5b-slips-immune-summarization) | Incident summary |
| Model | [stratosphere/qwen2.5-1.5b-slips-immune-risk](https://huggingface.co/stratosphere/qwen2.5-1.5b-slips-immune-risk) | Cause and risk analysis |
| Model | [stratosphere/qwen2.5-1.5b-slips-immune-unified](https://huggingface.co/stratosphere/qwen2.5-1.5b-slips-immune-unified) | Summary, cause and risk in one model |
| Dataset | [stratosphere/immune-summary-sft-dataset](https://huggingface.co/datasets/stratosphere/immune-summary-sft-dataset) | Training data, summaries |
| Dataset | [stratosphere/immune-risk-sft-dataset](https://huggingface.co/datasets/stratosphere/immune-risk-sft-dataset) | Training data, cause and risk |
| Dataset | [stratosphere/immune-unified-sft-dataset](https://huggingface.co/datasets/stratosphere/immune-unified-sft-dataset) | Training data, unified model |
| Dataset | [stratosphere/immune-small-models-eval](https://huggingface.co/datasets/stratosphere/immune-small-models-eval) | Model answers used in the evaluation |

The Qwen3.5-0.8B repositories include the GGUF files (q4_k_m, q5_k_m, q8_0) for llama.cpp and Ollama. The Qwen2.5-1.5B
models are available in GGUF on Ollama: [stratosphere/qwen2.5-1.5b-slips-immune-summarization](https://ollama.com/stratosphere/qwen2.5-1.5b-slips-immune-summarization),
[-risk](https://ollama.com/stratosphere/qwen2.5-1.5b-slips-immune-risk) and
[-unified](https://ollama.com/stratosphere/qwen2.5-1.5b-slips-immune-unified). The Qwen3.5-0.8B model cards include the
exact prompts and a llama.cpp command to run them.

## Repository layout

| Folder | What it contains |
|---|---|
| [`alert_summary/`](alert_summary/) | From Slips alerts to datasets: incident sampling, the compact DAG representation of an incident, answers from several LLMs, and the LLM-as-judge evaluation (`evaluate_pointwise.py`, `analyze_pointwise.py`). Judge results in [`results/pointwise/`](alert_summary/results/pointwise/). Start with [`WORKFLOWS_OVERVIEW.md`](alert_summary/WORKFLOWS_OVERVIEW.md). |
| [`unsloth-scripts/`](unsloth-scripts/) | Fine-tuning with Unsloth (QLoRA), the dequantized merge (`merge_dequant.py`), GGUF export, inference and the fine-tuning and evaluation reports. Raspberry Pi 5 benchmarks in [`rpi_bench/`](unsloth-scripts/rpi_bench/), training-machine run scripts in [`small_models/`](unsloth-scripts/small_models/). |
| [`benchmark_models/`](benchmark_models/) | Speed and memory benchmarks of models served by Ollama. |
| [`llm-unittest/`](llm-unittest/) | [Promptfoo](https://github.com/promptfoo/promptfoo) test suite for small models on security tasks (JSON actions, Zeek analysis, tool use). |
| [`zeek-signatures/`](zeek-signatures/) | LLM-based generation and validation of Zeek signatures. |
| [`zeek_dynamic_reloading_of_regex/`](zeek_dynamic_reloading_of_regex/) | Zeek script that matches HTTP URIs against a regex feed reloaded at runtime. |
| [`multi_line_chart_plotter/`](multi_line_chart_plotter/) | Small CSV plotting utility for benchmark results. |
| [`rpi_temperature_logger/`](rpi_temperature_logger/) | Raspberry Pi temperature logger. |
| [`web/`](web/) | Dashboards of the earlier model evaluation. |

## Acknowledgements

The models were fine-tuned and evaluated on the GPU infrastructure of
[MetaCentrum](https://metacentrum.cz/), part of e-INFRA CZ. Computational resources were provided by the e-INFRA CZ
project (ID:90254), supported by the Ministry of Education, Youth and Sports of the Czech Republic.

## License

GPL-2.0, see [LICENSE](LICENSE).
