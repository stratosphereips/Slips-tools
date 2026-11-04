"""Merge a QLoRA adapter into the *dequantized* 4-bit base it was trained on (instead of the
original 16-bit weights, as unsloth's merged_16bit does) and save a 16-bit model.

Usage:
  merge_dequant.py ADAPTER_DIR BASE_16BIT OUT_DIR
      The adapter's base is a pre-quantized 4-bit checkpoint (e.g. unsloth/Qwen3-0.6B-unsloth-bnb-4bit);
      BASE_16BIT is the matching 16-bit model, used as the skeleton.

  merge_dequant.py --unsloth ADAPTER_DIR MERGED_16BIT_DIR OUT_DIR
      The adapter's base was quantized at load time by unsloth (e.g. unsloth/Qwen3.5-0.8B with
      load_in_4bit). The base is loaded through unsloth exactly as in training, and the weights of
      the quantized layers in unsloth's merged_16bit checkpoint are replaced with
      dequant(4-bit) + LoRA delta. Everything else (unquantized layers, vision tower, MTP head) is
      kept from the merged checkpoint, which works for multimodal models such as Qwen3.5.
"""
import sys, torch, bitsandbytes as bnb


def dequant_merged_state(model):
    """name.weight -> dequant(4-bit) + LoRA delta (or + nothing) for the layers that matter."""
    state, n_lora, n_deq = {}, 0, 0
    for name, module in model.named_modules():
        if name.endswith(".base_layer"):
            continue  # handled through its LoRA wrapper
        lora = hasattr(module, "lora_A") and "default" in getattr(module, "lora_A", {})
        base_layer = module.get_base_layer() if lora else module
        if isinstance(base_layer, bnb.nn.Linear4bit):
            w = bnb.functional.dequantize_4bit(base_layer.weight.data, base_layer.weight.quant_state).to(torch.float32)
            n_deq += 1
        elif lora and isinstance(base_layer, torch.nn.Linear):
            w = base_layer.weight.data.to(torch.float32)
        else:
            continue
        if lora:
            w = w + module.get_delta_weight("default").to(torch.float32)
            n_lora += 1
        state[name + ".weight"] = w.to(torch.bfloat16).cpu()
    print(f"dequantized {n_deq} layers, merged LoRA into {n_lora}")
    return state


def merge_pre_quantized(adapter, base16, out):
    import json
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    base4 = json.load(open(f"{adapter}/adapter_config.json"))["base_model_name_or_path"]
    print("4-bit base:", base4, "| 16-bit skeleton:", base16)

    m4 = AutoModelForCausalLM.from_pretrained(base4, device_map="cuda", dtype=torch.bfloat16)
    peft_model = PeftModel.from_pretrained(m4, adapter)
    state = dequant_merged_state(peft_model.base_model.model)

    m16 = AutoModelForCausalLM.from_pretrained(base16, dtype=torch.bfloat16)
    own = m16.state_dict()
    missing = [k for k in state if k not in own]
    assert not missing, missing[:5]
    # Non-quantized params (embeddings, norms, lm_head) are taken from the 4-bit checkpoint too
    for k, v in m4.state_dict().items():
        k2 = k.replace("base_model.model.", "").replace(".base_layer", "")
        if k2 in own and k2 not in state and v.dtype in (torch.bfloat16, torch.float16, torch.float32) and v.shape == own[k2].shape:
            state[k2] = v.to(torch.bfloat16).cpu()
    m16.load_state_dict(state, strict=False)
    m16.save_pretrained(out)
    AutoTokenizer.from_pretrained(adapter).save_pretrained(out)
    print("saved", out, "| params replaced:", len(state), "of", len(own))


def merge_unsloth(adapter, merged16, out):
    import glob, os, shutil
    from safetensors.torch import load_file, save_file
    from unsloth import FastLanguageModel

    model, _ = FastLanguageModel.from_pretrained(adapter, max_seq_length=4096, load_in_4bit=True)
    state = dequant_merged_state(model.base_model.model)

    shutil.copytree(merged16, out)
    replaced = set()
    for f in sorted(glob.glob(os.path.join(out, "*.safetensors"))):
        tensors = load_file(f)
        hits = [k for k in tensors if k in state]
        for k in hits:
            assert tensors[k].shape == state[k].shape, (k, tensors[k].shape, state[k].shape)
            tensors[k] = state[k].to(tensors[k].dtype)
        replaced.update(hits)
        if hits:
            save_file(tensors, f, metadata={"format": "pt"})
    missing = sorted(set(state) - replaced)
    assert not missing, missing[:5]
    print("saved", out, "| weights replaced:", len(replaced))


if __name__ == "__main__":
    if sys.argv[1] == "--unsloth":
        merge_unsloth(*sys.argv[2:5])
    else:
        merge_pre_quantized(*sys.argv[1:4])
