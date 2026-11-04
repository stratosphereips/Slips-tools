import sys, collections, torch, bitsandbytes as bnb
from unsloth import FastLanguageModel
from safetensors import safe_open
import glob
adapter, merged = sys.argv[1:3]
model, tok = FastLanguageModel.from_pretrained(adapter, max_seq_length=4096, load_in_4bit=True)
print(type(model), type(model.base_model.model))
types = collections.Counter()
lin4 = []
for n, m in model.base_model.model.named_modules():
    if isinstance(m, bnb.nn.Linear4bit): lin4.append(n)
    types[type(m).__name__] += 1
print({k: v for k, v in types.items() if 'Linear' in k or 'lora' in k.lower()})
print('Linear4bit sample:', lin4[:3], len(lin4))
keys = set()
for f in glob.glob(f"{merged}/*.safetensors"):
    with safe_open(f, "pt") as s: keys |= set(s.keys())
print('merged keys', len(keys), sorted(keys)[:3])
mtp = [k for k in keys if 'mtp' in k]; vis = [k for k in keys if 'visual' in k]
print('mtp', len(mtp), 'visual', len(vis))
print([n for n,_ in model.base_model.model.named_parameters()][:3])
