# Fine-Tuning Small Language Models for Slips (NLnet Task 37)

**Project:** Slips Immune I (NLnet 2024-04-415)  
**Task:** fine-tune very small language models (Qwen3-0.6B, Qwen3.5-0.8B) for the same security
analysis tasks as the Qwen2.5-1.5B models: incident summarization and cause/risk analysis.  
**Evaluation of these models:** [`MODEL_EVALUATION_REPORT.md`](MODEL_EVALUATION_REPORT.md) (NLnet task B10)

---

## 1. Why Smaller Models

Slips is meant to run on small devices, and our reference device is a Raspberry Pi 5 with 8 GB of RAM,
a 4-core ARM CPU and no GPU. Our first fine-tuned models, based on Qwen2.5-1.5B, already run there:
one model summarizes Slips incidents, the other explains their cause and assesses their risk. But they
are close to the limit of what the Pi can do comfortably. A 4-bit GGUF file of the 1.5B model is about
1 GB, and processing a typical incident takes minutes.

Since we trained those models, newer and smaller model families have appeared. Qwen3 and Qwen3.5 claim
more capability per parameter than Qwen2.5, and Qwen3.5 adds an architecture designed to keep long inputs
cheap. So the question for this task was simple:

> Can a model two or three times smaller, trained in exactly the same way, do the same job as our
> Qwen2.5-1.5B models?

To answer it fairly we changed only one thing, the base model. Everything else (datasets, prompts,
hyperparameters, training length) stayed identical to the Qwen2.5-1.5B runs.

## 2. The Two Candidates

| | Qwen2.5-1.5B (reference) | Qwen3-0.6B | Qwen3.5-0.8B |
|---|---|---|---|
| Size vs reference | 1× | 2.5× smaller | 2× smaller |
| Attention | full attention, 28 layers | full attention, 28 layers | hybrid: 6 full-attention + 18 linear-attention layers |
| Tokenizer | Qwen2.5 (152k) | same as Qwen2.5 | new (248k) |
| Extras | — | thinking mode (disabled) | vision encoder, multi-token-prediction head |

The two candidates are interesting for different reasons:

- **Qwen3-0.6B** is the cleanest comparison. It shares the Qwen2.5 tokenizer, so it sees exactly the same
  tokens and its training loss can be compared directly with the reference.
- **Qwen3.5-0.8B** is the most promising for the Pi. Only 6 of its 24 layers use full attention; the
  rest use linear attention with a fixed-size state. That means its memory per input token is much
  smaller, which matters when every incident is a prompt of a few thousand tokens. It is also the least
  standard model: a different tokenizer, a vision encoder we do not need, and an extra prediction head.

## 3. Same Recipe, Different Base

The training recipe is the one used for the published Qwen2.5-1.5B models:

| | Summary | Cause / risk |
|---|---|---|
| Training data | 461 incidents (52 held out for evaluation) | 1,328 examples (148 held out) |
| Dataset on Hugging Face | `stratosphere/immune-summary-sft-dataset` | `stratosphere/immune-risk-sft-dataset` |
| Method | QLoRA with Unsloth: 4-bit base model, LoRA adapter trained on top | same |
| Hyperparameters | LoRA r=64, alpha 64, RSLoRA, dropout 0, lr 2e-5 cosine, 3 epochs, effective batch 16, max length 4,096 tokens, bf16 | same |
| Prompt format | ChatML, no thinking tags, loss on the answer only | same |

Each model gets two adapters, one per task, exactly like the reference.

Only one adjustment was needed, and it was for Qwen3.5-0.8B. The default LoRA target list only covers
standard attention projections, which in Qwen3.5 exist in just 6 of the 24 layers. With the default list
only 4% of the model would be adapted, much less than what r=64 means for the other models. We added the
linear-attention projections (`in_proj_qkv`, `in_proj_z`, `out_proj`) so every layer gets an adapter. The
vision encoder is left untouched.

## 4. Training Was the Easy Part

All four runs finished in minutes on a single NVIDIA A40:

| Model | Task | Trainable params | Records used (train / eval) | Time | Final train loss | Final eval loss |
|-------|------|------------------|-----------------------------|------|------------------|-----------------|
| Qwen2.5-1.5B (reference) | summary | — | ~301 / — | — | 0.217 | **0.196** |
| Qwen3-0.6B | summary | 40.4M | 301/461 / 34/52 | 7 min | 0.201 | 0.203 |
| Qwen3.5-0.8B | summary | 40.9M | 299/461 / 34/52 | 13 min | 0.194 | **0.178** |
| Qwen2.5-1.5B (reference) | risk | — | ~912 / — | — | 1.057 | **1.198** |
| Qwen3-0.6B | risk | 40.4M | 912/1328 / 96/148 | 14 min | 1.123 | 1.270 |
| Qwen3.5-0.8B | risk | ~41M | 908/1328 / 96/148 | 28 min | 0.948 | **1.173** |

The losses gave a first, encouraging signal:

- **Qwen3-0.6B** ends slightly above the reference on both tasks (summary 0.203 vs 0.196, risk 1.270 vs
  1.198). Since the tokenizer is the same, this comparison is direct: a small gap for a model 2.5× smaller.
- **Qwen3.5-0.8B** has the lowest eval loss on both tasks. Its tokenizer is different, so per-token losses
  are only indicative. Whether the answers are actually better is a question for the evaluation (task B10).
- Qwen3.5 trains about 2× slower than Qwen3 at similar size, because its linear-attention layers do not
  use the optimized kernels in our setup.

The "records used" column also shows an inherited limitation. About a third of the records are longer
than the 4,096-token training limit and contribute nothing to training. These are the longest and most
complex incidents. We kept this on purpose so the comparison with the reference stays like for like (the
step counts are identical), and it is tracked as Slips-tools issue #39.

## 5. The Surprise: Merging the Adapter

Training produces an adapter, a small set of weights that sits on top of the base model. To export a
single model file for the Pi, the adapter has to be merged into the base weights. This is usually
treated as a formality, and it was where we found the most interesting problem of the task.

The first GGUF files of the Qwen3-0.6B risk model scored about 3 points lower than the
same model served in 4-bit, at every quantization level. That included q8_0, which is nearly lossless.
If even the 8-bit file was worse, the loss had to happen before quantization.

We took the merged model and ran it on 12 incidents with greedy decoding, in
different precisions, and looked at a simple marker of quality: how many specific IPs and ports each
cause analysis cites.

| How the merged Qwen3-0.6B risk model was run | Specific IPs/ports cited per answer | Words |
|---|---|---|
| 4-bit (NF4), as during training and evaluation | 1–5 (mean 3.0) | ~190 |
| 16-bit (fp16) | 0 (one answer 1) | ~150 |
| 16-bit (bf16) | 0 (one answer 1) | ~145 |
| GGUF q8_0 via Ollama (6 incidents) | 0 | ~140 |

The GGUF file faithfully reproduced the merged 16-bit model. It was the 16-bit model itself that had lost
part of the fine-tuning.

**The cause.** With QLoRA, the adapter is trained on top of the **4-bit** version of the base model. The
standard merge (Unsloth's `merged_16bit`) adds it to the **original 16-bit** weights instead. Those are
close to the 4-bit weights, but not equal. For a 0.6B model the difference was enough to change the
behaviour: the adapter was correcting a model that is not quite the one it is now attached to. Serving the
merged model in 4-bit again happened to hide the problem, because it brought the base back close to what
the adapter had seen.

**The fix.** We wrote [`merge_dequant.py`](merge_dequant.py), which merges the adapter into the
**dequantized 4-bit weights**, exactly the weights used during training (the "dq merge"). With it, the
16-bit model behaves like the 4-bit one again (about 2 specific IPs/ports per answer, ~175 words). For
Qwen3.5-0.8B, whose base is quantized on the fly by Unsloth rather than loaded from a 4-bit checkpoint,
the script loads the adapter through Unsloth exactly as in training and rebuilds the 186 quantized layers
(`--unsloth` option). The vision encoder and the extra prediction head are kept as they are.

The dq merge is not simply "the better merge". It fixed the Qwen3-0.6B risk model, made no
difference for Qwen3.5-0.8B, and the full-precision evaluation later showed that the better merge depends
on the model and the task (see [Full Precision (BF16) — Summary](MODEL_EVALUATION_REPORT.md#full-precision-bf16--summary)
in the evaluation report). Our practice now is to build both merges and evaluate them, instead of assuming
the merge is neutral. The finding was reported as Slips-tools issue #30.

## 6. Getting the Models onto the Pi

The merged models are converted to GGUF, the format of llama.cpp, which runs efficiently on CPUs and is
also what Ollama uses. Each model is exported at three quantization levels:

| Model | q4_k_m | q5_k_m | q8_0 |
|---|---|---|---|
| Qwen3-0.6B | 379 MB | 424 MB | 610 MB |
| Qwen3.5-0.8B | 505 MB | 552 MB | 775 MB |
| Qwen2.5-1.5B (reference) | 986 MB | 1.1 GB | 1.6 GB |

The 4-bit Qwen3.5-0.8B file is half the size of the reference. Getting there took three fixes, each of
which would have silently broken the deployment:

1. **Qwen3.5's extra prediction head.** Qwen3.5 ships a multi-token-prediction (MTP) head, used only for
   speculative decoding. The llama.cpp converter adds it as an extra layer, and Ollama 0.19 refuses to
   load the file. Since the head is not fine-tuned and not needed for normal generation, we export
   without it (`--no-mtp`).
2. **Unbounded answers.** Ollama's OpenAI-compatible endpoint ignores the `max_completion_tokens` parameter
   our scripts send. One request generated 81,920 tokens in almost 8 minutes before stopping. The output
   limit is now set inside the model file itself (`num_predict`: 1,024 tokens for summaries, 512 for risk).
3. **The hidden system prompt.** The chat template used in training inserts Qwen's default system prompt
   ("You are Qwen, created by Alibaba Cloud…") when a request has none. The risk training examples have no
   system message, so the models were trained with that default in place. The Ollama model file we had
   copied from the Qwen2.5 models did not have it, so we added it (`SYSTEM`). In our tests the effect on
   scores was small (within ±0.75 points), but the deployed model should see what it saw in training.

The third fix also applied to our published Qwen2.5-1.5B models on Ollama, which were missing the same
default. Their summary and risk tags were rebuilt and republished; the unified model is still pending
(Slips-tools issue #29).

## 7.Published Models

- **Qwen3.5-0.8B summary and risk models** on Hugging Face: `stratosphere/qwen3.5-0.8b-slips-immune-summarization`
  and `stratosphere/qwen3.5-0.8b-slips-immune-risk`. Each repository has the BF16 weights (dq merge,
  loadable as a text-only model with Transformers), the GGUF files at q4_k_m, q5_k_m and q8_0, the LoRA
  adapter, the training configuration, and a model card with the exact prompts.
- **Qwen3-0.6B is not published.** It was trained and evaluated in the same way, but its summary model is
  unstable once quantized (some quantization levels leave parts of the output template unfilled) and it
  slows down the most on long incidents. Its configurations are in this repository.

## 8. Conclusions

- **Smaller, newer models can replace the 1.5B model with the same recipe.** No new data and no new
  hyperparameters were needed; only Qwen3.5's linear-attention layers needed extra adapter targets. How
  well they do is measured in the evaluation report (task B10).
- **Merging is not a formality for very small models.** The standard QLoRA merge can lose part of the
  fine-tuning, and the alternative is not always better. Both should be built and evaluated.
- **Export details matter as much as training.** A missing output limit or system prompt does not raise an
  error; it just makes the deployed model slower or slightly different from the one that was evaluated.
- **Open points for the next training round:** the 4,096-token limit that drops the longest incidents
  (#39), summary targets wrapped in code fences (#40), and training for chunked summarization of long
  incidents (#36).

---

## Appendix: Reproducing the Runs

**Environment:** NVIDIA A40 46 GB (e-infra training machine), torch 2.14.1+cu130, unsloth 2026.10.8,
transformers 5.17.0, trl 1.15.0. Training on 2026-10-26; export on 2026-10-28/29 with Ollama 0.19.0 and
llama.cpp.

**Scripts:**
- `train_small.py`: training (a copy of `train_qwen.py` that reads the chat format from the config)
- `merge_dequant.py`: dequantized merge (`--unsloth` for Qwen3.5)
- `quantize_to_ollama_small.sh`: GGUF conversion and quantization, Ollama model file (`--no-mtp`,
  `--num-predict`); builds locally, `--push` publishes
- `small_models/`: the run scripts used on the training machine, described in its README

**Configurations and outputs:**

| Config | Base model | Adapter | Merged 16-bit model |
|--------|-----------|---------|---------------------|
| `config_summary_qwen3-0.6b.yaml` | `unsloth/Qwen3-0.6B` | `qwen3_0.6b_summary_finetuned` | `qwen3_0.6b_summary_finetuned_merged_16bit` (1.2 GB) |
| `config_risk_qwen3-0.6b.yaml` | `unsloth/Qwen3-0.6B` | `qwen3_0.6b_risk_finetuned` | `qwen3_0.6b_risk_finetuned_merged_16bit` (1.2 GB) |
| `config_summary_qwen3.5-0.8b.yaml` | `unsloth/Qwen3.5-0.8B` | `qwen3.5_0.8b_summary_finetuned` | `qwen3.5_0.8b_summary_finetuned_merged_16bit` (1.7 GB, incl. vision encoder) |
| `config_risk_qwen3.5-0.8b.yaml` | `unsloth/Qwen3.5-0.8B` | `qwen3.5_0.8b_risk_finetuned` | `qwen3.5_0.8b_risk_finetuned_merged_16bit` (1.7 GB, incl. vision encoder) |

Reference values for Qwen2.5-1.5B are read from the `trainer_state.json` of the published models
(`config_summary_4096_20gb.yaml`, `config_risk_4096_20gb.yaml`).
