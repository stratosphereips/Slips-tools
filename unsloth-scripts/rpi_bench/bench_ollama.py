"""Raspberry Pi 5 benchmark of the B11 Ollama models (task B11, plan step 6).

Standard library only, so it runs with the Pi's system python. For each model:
  1. unload everything, then load the model with an empty request (cold load time);
  2. send every prompt of its task from prompts.json (built by prepare_prompts.py) through
     /api/chat with temperature 0 and the Modelfile's num_ctx / num_predict, as in the
     quality evaluation; the model stays loaded between prompts (keep_alive overrides
     the service's OLLAMA_KEEP_ALIVE=0);
  3. record Ollama's own timings per request (prompt eval = time to first token, generation
     tokens/s, total), the runner's resident memory, SoC temperature and throttling flags.

One JSON line per request is appended to the results file; finished (model, prompt) pairs are
skipped on re-run.

Usage (on the Pi):
  python3 bench_ollama.py --prompts prompts.json --out results.jsonl \
      --models stratosphere/qwen3.5-0.8b-slips-immune-summary-dq:q4_k_m ...
"""
import argparse, json, os, subprocess, time, urllib.request

OLLAMA = 'http://localhost:11434'


def api(path, payload, timeout=3600):
    req = urllib.request.Request(OLLAMA + path, data=json.dumps(payload).encode(),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def loaded_models():
    with urllib.request.urlopen(OLLAMA + '/api/ps', timeout=30) as r:
        return [m['name'] for m in json.loads(r.read()).get('models', [])]


def unload_all():
    for name in loaded_models():
        api('/api/generate', {'model': name, 'keep_alive': 0})
    for _ in range(30):
        if not loaded_models():
            return
        time.sleep(1)


def runner_rss_mb():
    """Resident memory of the Ollama model runner(s), in MB."""
    out = subprocess.run(['ps', '-C', 'ollama', '-o', 'rss=,args='], capture_output=True, text=True).stdout
    return round(sum(int(l.split()[0]) for l in out.splitlines() if ' runner' in l) / 1024, 1)


def soc_state():
    def cmd(*a):
        try:
            return subprocess.run(['vcgencmd', *a], capture_output=True, text=True, timeout=5).stdout.strip()
        except Exception:
            return ''
    t = cmd('measure_temp').replace("temp=", '').replace("'C", '')
    return {'temp_c': float(t) if t else None, 'throttled': cmd('get_throttled').replace('throttled=', '')}


def ns(v):
    return round(v / 1e9, 3) if v else 0.0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--prompts', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--models', nargs='+', required=True)
    p.add_argument('--cooldown', type=int, default=60,
                   help='seconds idle before each model, so the SoC starts every model cool')
    args = p.parse_args()

    prompts = json.load(open(args.prompts))
    done = set()
    if os.path.exists(args.out):
        for l in open(args.out):
            r = json.loads(l)
            done.add((r['model'], r['incident_id'], r['call']))

    for model in args.models:
        task = 'summary' if '-summary' in model else 'risk'
        todo = [q for q in prompts if q['task'] == task and (model, q['incident_id'], q['call']) not in done]
        if not todo:
            continue
        unload_all()
        time.sleep(args.cooldown)
        t0 = time.time()
        load = api('/api/generate', {'model': model, 'keep_alive': '60m'})
        load_s = round(time.time() - t0, 3)
        idle_rss = runner_rss_mb()
        print(f"{time.strftime('%T')} {model}: loaded in {load_s}s, runner {idle_rss} MB, {len(todo)} prompts", flush=True)

        for q in todo:
            before = soc_state()
            t0 = time.time()
            r = api('/api/chat', {'model': model, 'stream': False, 'keep_alive': '60m',
                                  'messages': [{'role': 'user', 'content': q['prompt']}],
                                  'options': {'temperature': 0}})
            wall = round(time.time() - t0, 3)
            after = soc_state()
            rec = {
                'model': model, 'task': task, 'call': q['call'], 'incident_id': q['incident_id'],
                'dag_words': q['dag_words'],
                'prompt_tokens': r.get('prompt_eval_count', 0), 'output_tokens': r.get('eval_count', 0),
                'prompt_eval_s': ns(r.get('prompt_eval_duration')), 'eval_s': ns(r.get('eval_duration')),
                'load_s': ns(r.get('load_duration')), 'total_s': ns(r.get('total_duration')), 'wall_s': wall,
                'prompt_tps': round(r['prompt_eval_count'] / ns(r['prompt_eval_duration']), 2) if r.get('prompt_eval_duration') else None,
                'gen_tps': round(r['eval_count'] / ns(r['eval_duration']), 2) if r.get('eval_duration') else None,
                'done_reason': r.get('done_reason'),
                'runner_rss_mb': runner_rss_mb(), 'model_load_s': load_s, 'idle_rss_mb': idle_rss,
                'temp_before_c': before['temp_c'], 'temp_after_c': after['temp_c'], 'throttled': after['throttled'],
                'answer': r.get('message', {}).get('content', ''),
                'time': time.strftime('%F %T'),
            }
            with open(args.out, 'a') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            print(f"  {q['call']:7} {q['incident_id'][:8]} in={rec['prompt_tokens']:5} out={rec['output_tokens']:4} "
                  f"pp={rec['prompt_tps']} tg={rec['gen_tps']} t={wall}s {after['temp_c']}C {after['throttled']}", flush=True)
    unload_all()
    print('BENCH_DONE', flush=True)


if __name__ == '__main__':
    main()
