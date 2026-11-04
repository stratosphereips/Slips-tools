"""Build the Raspberry Pi 5 benchmark prompts (task B11, plan step 6).

Takes N incidents from each B11 eval set (default: the 5 closest to the median DAG length, the
typical case; --pick spread: evenly over all lengths) and builds the exact prompts used in the
quality evaluation:
  summary: run_finetuned_inference.build_merged_prompt  (--prompt-format merged)
  cause / risk: run_finetuned_inference_risk.build_cause_prompt / build_risk_prompt
Writes rpi_bench/prompts.json, read by bench_ollama.py on the Pi (which needs no project imports).

Usage: python3 rpi_bench/prepare_prompts.py [--n 10]
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run_finetuned_inference import build_merged_prompt
from run_finetuned_inference_risk import build_cause_prompt, build_risk_prompt

EVAL = os.path.join(os.path.dirname(HERE), 'eval_results', 'b11', 'quant')


def spread(dataset, n):
    """n incidents evenly spaced by DAG length (shortest to longest)."""
    ordered = sorted(dataset, key=lambda e: len(e['dag_analysis'].split()))
    if n >= len(ordered):
        return ordered
    return [ordered[round(i * (len(ordered) - 1) / (n - 1))] for i in range(n)]


def median(dataset, n):
    """The n incidents closest to the median DAG length (the typical case)."""
    ordered = sorted(dataset, key=lambda e: len(e['dag_analysis'].split()))
    start = max(0, len(ordered) // 2 - n // 2)
    return ordered[start:start + n]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--n', type=int, default=5, help='incidents per task')
    p.add_argument('--pick', choices=['median', 'spread'], default='median',
                   help='median: n incidents around the median length; spread: evenly over all lengths')
    p.add_argument('--out', default=os.path.join(HERE, 'prompts.json'))
    args = p.parse_args()
    pick = median if args.pick == 'median' else spread

    summary = json.load(open(os.path.join(EVAL, 'summary_eval_input.json')))
    risk = json.load(open(os.path.join(EVAL, 'risk_eval_input.json')))
    prompts = []
    for e in pick(summary, args.n):
        prompts.append({'task': 'summary', 'call': 'summary', 'incident_id': e['incident_id'],
                        'dag_words': len(e['dag_analysis'].split()), 'prompt': build_merged_prompt(e['dag_analysis'])})
    for e in pick(risk, args.n):
        for call, build in (('cause', build_cause_prompt), ('risk', build_risk_prompt)):
            prompts.append({'task': 'risk', 'call': call, 'incident_id': e['incident_id'],
                            'dag_words': len(e['dag_analysis'].split()), 'prompt': build(e)})
    json.dump(prompts, open(args.out, 'w'), indent=1, ensure_ascii=False)
    print(f"{len(prompts)} prompts -> {args.out}")


if __name__ == '__main__':
    main()
