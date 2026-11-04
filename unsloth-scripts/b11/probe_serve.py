"""Load each model the way serve_model.py does (NF4) and show template + a short greedy reply."""
import sys, time, torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

msgs = [{"role": "user", "content": "In one sentence: what is a horizontal port scan?"}]
for name in sys.argv[1:]:
    print("\n=====", name, flush=True)
    try:
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(name)
        model = AutoModelForCausalLM.from_pretrained(name, device_map="auto", quantization_config=BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True, bnb_4bit_quant_type="nf4"))
        model.eval()
        print("class:", type(model).__name__, "| load %.0fs" % (time.time() - t0))
        prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        print("template:", repr(prompt[-120:]))
        inputs = tok(prompt, return_tensors="pt").to("cuda")
        t0 = time.time()
        out = model.generate(**inputs, max_new_tokens=150, pad_token_id=tok.eos_token_id, do_sample=False, use_cache=True)
        n = out.shape[-1] - inputs["input_ids"].shape[-1]
        print("reply (%d tok, %.1f tok/s):" % (n, n / (time.time() - t0)), repr(tok.decode(out[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True)[:300]))
        del model; torch.cuda.empty_cache()
    except Exception as e:
        print("FAILED:", type(e).__name__, str(e)[:400])
