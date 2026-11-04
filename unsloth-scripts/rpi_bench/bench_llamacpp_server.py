"""Raspberry Pi 5 benchmark of the B11 models on llama.cpp (llama-server), task B11 plan step 6.

The llama.cpp counterpart of bench_ollama.py, made to be a like-for-like comparison:
  - same GGUF files that Ollama serves (~/b11_models/gguf_*/<quant>/), same prompts.json;
  - the prompt is rendered exactly as Ollama renders it from the Modelfile (same SYSTEM
    message and ChatML TEMPLATE) and sent raw to /completion, so both runtimes see the
    same tokens (compare prompt_tokens with the Ollama results);
  - same Modelfile parameters: n_ctx 8192, n_predict 1024 (summary) / 512 (risk), stop
    <|im_end|> and <|endoftext|>, temperature 0 (greedy), 4 threads;
  - prompt caching off: each request is evaluated from scratch, as in the Ollama run
    (where cause and risk took the same time to first token);
  - same procedure: cooldown, cold start (server start until ready = load time), the
    model stays loaded for all prompts of its task, timings from the runtime itself.

Records the same fields as bench_ollama.py (runner_rss_mb is the llama-server process)
plus the runtime name, one JSON line per request; finished (model, prompt) pairs are skipped.

Usage (on the Pi):
  python3 bench_llamacpp_server.py --prompts prompts.json --out results_llamacpp.jsonl \
      --models stratosphere/qwen3.5-0.8b-slips-immune-summary-dq:q4_k_m ...
"""
import argparse, glob, json, os, subprocess, time, urllib.request

from bench_ollama import loaded_models, soc_state, unload_all

SERVER = os.path.expanduser('~/llama.cpp/build/bin/llama-server')
MODELS = os.path.expanduser('~/b11_models')
PORT = 8090
URL = f'http://127.0.0.1:{PORT}'
SYSTEM = 'You are Qwen, created by Alibaba Cloud. You are a helpful assistant.'


def chatml(prompt):
    """Ollama's rendering of the Modelfile TEMPLATE with SYSTEM, ending at the assistant turn."""
    return (f'<|im_start|>system\n{SYSTEM}<|im_end|>\n'
            f'<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n')


def gguf_path(model):
    """stratosphere/qwen3.5-0.8b-slips-immune-risk-dq:q4_k_m -> its GGUF under ~/b11_models."""
    name, quant = model.split('/')[1].split(':')
    base, task = name.split('-slips-immune-')
    task = task.removesuffix('-dq')
    base = base.replace('-', '_', 1)  # qwen3.5-0.8b -> qwen3.5_0.8b
    hits = [p for p in glob.glob(f'{MODELS}/gguf_{base}_{task}_*/{quant}/*.gguf') if '_std' not in p]
    assert len(hits) == 1, (model, hits)
    return hits[0]


def post(path, payload, timeout=3600):
    req = urllib.request.Request(URL + path, data=json.dumps(payload).encode(),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def start_server(gguf):
    proc = subprocess.Popen([SERVER, '-m', gguf, '-c', '8192', '-t', '4', '-np', '1',
                             '--host', '127.0.0.1', '--port', str(PORT), '--no-webui'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    while True:
        try:
            with urllib.request.urlopen(URL + '/health', timeout=5) as r:
                if json.loads(r.read()).get('status') == 'ok':
                    return proc, round(time.time() - t0, 3)
        except Exception:
            pass
        if proc.poll() is not None:
            raise RuntimeError(f'llama-server exited ({proc.returncode}) for {gguf}')
        time.sleep(0.2)


def rss_mb(pid):
    out = subprocess.run(['ps', '-p', str(pid), '-o', 'rss='], capture_output=True, text=True).stdout
    return round(int(out.strip() or 0) / 1024, 1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--prompts', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--models', nargs='+', required=True)
    p.add_argument('--cooldown', type=int, default=60,
                   help='seconds idle before each model, so the SoC starts every model cool')
    args = p.parse_args()

    if loaded_models():  # nothing else may compete for CPU and RAM
        unload_all()
    prompts = json.load(open(args.prompts))
    done = set()
    if os.path.exists(args.out):
        for l in open(args.out):
            r = json.loads(l)
            done.add((r['model'], r['incident_id'], r['call']))

    for model in args.models:
        task = 'summary' if '-summary' in model else 'risk'
        n_predict = 1024 if task == 'summary' else 512
        todo = [q for q in prompts if q['task'] == task and (model, q['incident_id'], q['call']) not in done]
        if not todo:
            continue
        gguf = gguf_path(model)
        time.sleep(args.cooldown)
        proc, load_s = start_server(gguf)
        try:
            idle_rss = rss_mb(proc.pid)
            print(f"{time.strftime('%T')} {model}: loaded in {load_s}s, server {idle_rss} MB, {len(todo)} prompts", flush=True)
            for q in todo:
                before = soc_state()
                t0 = time.time()
                r = post('/completion', {'prompt': chatml(q['prompt']), 'n_predict': n_predict,
                                         'temperature': 0, 'stop': ['<|im_end|>', '<|endoftext|>'],
                                         'cache_prompt': False})
                wall = round(time.time() - t0, 3)
                after = soc_state()
                t = r['timings']
                rec = {
                    'runtime': 'llama.cpp', 'model': model, 'gguf': gguf, 'task': task, 'call': q['call'],
                    'incident_id': q['incident_id'], 'dag_words': q['dag_words'],
                    'prompt_tokens': t['prompt_n'], 'output_tokens': t['predicted_n'],
                    'prompt_eval_s': round(t['prompt_ms'] / 1000, 3), 'eval_s': round(t['predicted_ms'] / 1000, 3),
                    'total_s': round((t['prompt_ms'] + t['predicted_ms']) / 1000, 3), 'wall_s': wall,
                    'prompt_tps': round(t['prompt_per_second'], 2), 'gen_tps': round(t['predicted_per_second'], 2),
                    'done_reason': 'length' if r.get('stop_type') == 'limit' else 'stop',
                    'runner_rss_mb': rss_mb(proc.pid), 'model_load_s': load_s, 'idle_rss_mb': idle_rss,
                    'temp_before_c': before['temp_c'], 'temp_after_c': after['temp_c'], 'throttled': after['throttled'],
                    'answer': r.get('content', ''),
                    'time': time.strftime('%F %T'),
                }
                with open(args.out, 'a') as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                print(f"  {q['call']:7} {q['incident_id'][:8]} in={rec['prompt_tokens']:5} out={rec['output_tokens']:4} "
                      f"pp={rec['prompt_tps']} tg={rec['gen_tps']} t={wall}s {after['temp_c']}C {after['throttled']}", flush=True)
        finally:
            proc.terminate()
            proc.wait()
    print('BENCH_DONE', flush=True)


if __name__ == '__main__':
    main()
