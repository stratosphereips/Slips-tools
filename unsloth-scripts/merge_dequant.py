"""Merge a QLoRA adapter into the *dequantized* 4-bit base it was trained on (instead of the
original 16-bit weights, as unsloth's merged_16bit does) and save a 16-bit model.

Usage: merge_dequant.py ADAPTER_DIR BASE_16BIT OUT_DIR
"""
import sys, torch, bitsandbytes as bnb
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

adapter, base16, out = sys.argv[1:4]
import json
base4 = json.load(open(f"{adapter}/adapter_config.json"))["base_model_name_or_path"]
print("4-bit base:", base4, "| 16-bit skeleton:", base16)

m4 = AutoModelForCausalLM.from_pretrained(base4, device_map="cuda", dtype=torch.bfloat16)
peft_model = PeftModel.from_pretrained(m4, adapter)

state, n_lora, n_deq = {}, 0, 0
for name, module in peft_model.base_model.model.named_modules():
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
