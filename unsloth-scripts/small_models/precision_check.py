"""Greedy cause answers of one merged model under NF4 / fp16 / bf16 for the first N risk incidents."""
import json, re, sys, torch
sys.path.insert(0, '/home/jovyan/slips-tools/unsloth-scripts')
import run_finetuned_inference_risk as r
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
M, N, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
d = json.load(open('/home/jovyan/b11_eval/standalone_risk_eval_input.json'))
d = sorted(d, key=lambda x: x['incident_id'])[:N]
tok = AutoTokenizer.from_pretrained(M)
spec = lambda t: len(set(re.findall(r'\d+\.\d+\.\d+\.\d+|\b\d{2,5}/(?:TCP|UDP)', t)))
res = {}
for mode in ['nf4', 'fp16', 'bf16']:
    kw = {'device_map': 'cuda'}
    if mode == 'nf4':
        kw['quantization_config'] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16,
                                                       bnb_4bit_use_double_quant=True, bnb_4bit_quant_type='nf4')
    else:
        kw['dtype'] = torch.float16 if mode == 'fp16' else torch.bfloat16
    model = AutoModelForCausalLM.from_pretrained(M, **kw).eval()
    for inc in d:
        p = r.build_cause_prompt(inc)
        txt = tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True)
        ids = tok(txt, return_tensors='pt').to('cuda')
        with torch.no_grad():
            g = model.generate(**ids, max_new_tokens=512, do_sample=False, pad_token_id=tok.eos_token_id)
        out = tok.decode(g[0][ids['input_ids'].shape[1]:], skip_special_tokens=True).strip()
        res.setdefault(inc['incident_id'], {})[mode] = out
        print(mode, inc['incident_id'][:8], 'specifics', spec(out), 'words', len(out.split()), flush=True)
    del model; torch.cuda.empty_cache()
json.dump(res, open(OUT, 'w'), indent=1)
