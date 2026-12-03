import json, sys, time, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
path, prompt_file = sys.argv[1], sys.argv[2]
tok = AutoTokenizer.from_pretrained(path)
model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16, device_map='auto')
print(type(model).__name__, sum(p.numel() for p in model.parameters()) / 1e6, 'M params')
p = json.load(open(prompt_file))
msgs = [{'role': 'user', 'content': p['prompt']}]
ids = tok.apply_chat_template(msgs, return_tensors='pt', add_generation_prompt=True, return_dict=True).to(model.device)
print(repr(tok.decode(ids['input_ids'][0][:30])))
t = time.time()
out = model.generate(**ids, max_new_tokens=400, do_sample=False)
print(round(time.time() - t, 1), 's')
print(tok.decode(out[0][ids['input_ids'].shape[1]:], skip_special_tokens=True))
