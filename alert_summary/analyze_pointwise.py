#!/usr/bin/env python3
"""
Analyze pointwise LLM-as-judge results (evaluate_pointwise.py JSONL) and write a markdown report.

Per model: mean score per criterion and aspect, mean total, win rate and mean rank.
Scores are absolute; win rate and rank are relative to the set of models compared
(--models), and are computed only on incidents where every compared model was judged.
Summary scores include a fixed format penalty for template text the answer left unfilled
(recorded by evaluate_pointwise.py, detected with a regex): severity_assessment is set to 1, and
if an event line still holds a template instruction, evidence_coverage and translation_clarity are
capped at 3. --no-format-penalty reports the raw judge scores.
For risk, the winner of an incident is the model with the highest cause + risk total
(the same rule as evaluate_risk.py). Ties share the win and the rank.

Usage:
    python3 analyze_pointwise.py results/pointwise/risk_gpt-oss-120b.jsonl -o report.md
    python3 analyze_pointwise.py results.jsonl --models "GPT-4o,Qwen2.5 1.5B FT,Qwen3-0.6B FT"
"""

import argparse
import json
from collections import defaultdict
from statistics import mean
from typing import Dict, List

ASPECT_ORDER = ['summary', 'cause', 'risk']
ASPECT_MAX = {'summary': 40, 'cause': 30, 'risk': 30}


def apply_format_penalty(r: Dict) -> bool:
    """Penalize a summary record with unfilled template text in place; True if penalized."""
    if 'template_leftovers' not in r:
        raise SystemExit(f"summary record without template flags ({r['model']}, {r['incident_id'][:8]}); "
                         "re-judge or backfill it, or use --no-format-penalty")
    if not r['template_leftovers']:
        return False
    scores = dict(r['scores'])
    scores['severity_assessment'] = 1
    if r['template_event_lines']:
        for d in ('evidence_coverage', 'translation_clarity', 'clarity'):  # 'clarity' in pointwise-v1
            if d in scores:
                scores[d] = min(scores[d], 3)
    r['judge_scores'], r['scores'], r['total'] = r['scores'], scores, sum(scores.values())
    return True


def load(path: str, judge: str = None, rubric: str = None, format_penalty: bool = True) -> List[Dict]:
    with open(path) as f:
        records = [json.loads(line) for line in f if line.strip()]
    # Keep the latest result per (incident, model, aspect, judge, rubric) if a run wrote duplicates
    latest = {}
    for r in records:
        latest[(r['incident_id'], r['model'], r['aspect'], r['judge'], r.get('rubric'))] = r
    records = list(latest.values())
    if rubric:
        records = [r for r in records if r.get('rubric') == rubric]
    # Scores of different rubric versions of the same aspect are not comparable
    for aspect in {r['aspect'] for r in records}:
        versions = sorted({r.get('rubric') for r in records if r['aspect'] == aspect})
        if len(versions) > 1:
            raise SystemExit(f"{path} mixes rubrics {versions} for {aspect}; pick one with --rubric")
    judges = sorted({r['judge'] for r in records})
    if judge:
        records = [r for r in records if r['judge'] == judge]
    elif len(judges) > 1:
        raise SystemExit(f"{path} mixes judges {judges}; pick one with --judge")
    for r in records:
        r['format_penalty'] = format_penalty and r['aspect'] == 'summary' and apply_format_penalty(r)
    return records


def rank_with_ties(totals: Dict[str, float]) -> Dict[str, float]:
    """Rank 1 = best; tied models get the mean of the positions they span."""
    ordered = sorted(totals.items(), key=lambda kv: -kv[1])
    ranks, i = {}, 0
    while i < len(ordered):
        j = i
        while j + 1 < len(ordered) and ordered[j + 1][1] == ordered[i][1]:
            j += 1
        for k in range(i, j + 1):
            ranks[ordered[k][0]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def analyze(records: List[Dict], models: List[str] = None, format_penalty: bool = True) -> str:
    aspects = [a for a in ASPECT_ORDER if any(r['aspect'] == a for r in records)]
    all_models = list(dict.fromkeys(r['model'] for r in records))
    models = models or all_models
    missing = [m for m in models if m not in all_models]
    if missing:
        raise SystemExit(f"no results for {missing}; available: {all_models}")

    # (incident, model) -> aspect -> record
    table = defaultdict(dict)
    category = {}
    for r in records:
        if r['model'] in models:
            table[(r['incident_id'], r['model'])][r['aspect']] = r
            category[r['incident_id']] = r['category']

    complete = sorted(iid for iid in category
                      if all(set(aspects) <= set(table.get((iid, m), {})) for m in models))

    lines = []
    judge = records[0]['judge']
    lines.append(f"# Pointwise LLM-as-Judge Results\n")
    rubrics = ', '.join(sorted({r.get('rubric', '?') for r in records}))
    lines.append(f"- **Judge:** `{judge}` (rubric `{rubrics}`, temperature 0)")
    lines.append(f"- **Aspects:** {', '.join(aspects)}")
    lines.append(f"- **Incidents compared:** {len(complete)} (all {len(models)} models judged on every aspect)")
    by_cat = defaultdict(int)
    for iid in complete:
        by_cat[category[iid]] += 1
    lines.append(f"- **Categories:** {', '.join(f'{c} {n}' for c, n in sorted(by_cat.items()))}")
    if 'summary' in aspects:
        penalized = sum(1 for r in records if r['format_penalty'] and r['model'] in models)
        lines.append(f"- **Format penalty:** {penalized} summaries left template text unfilled "
                     "(severity_assessment = 1; template text in an event line also caps evidence_coverage "
                     "and translation_clarity at 3)" if format_penalty
                     else "- **Format penalty:** off (raw judge scores)")
    empties = sum(1 for r in records if r.get('empty') and r['model'] in models)
    if empties:
        lines.append(f"- **Empty answers** (scored 1 on every criterion without a judge call): {empties}")
    lines.append("")

    def overall_table(incident_ids: List[str]) -> List[str]:
        wins = defaultdict(float)
        ranks = defaultdict(list)
        for iid in incident_ids:
            totals = {m: sum(table[(iid, m)][a]['total'] for a in aspects) for m in models}
            best = max(totals.values())
            winners = [m for m, t in totals.items() if t == best]
            for m in winners:
                wins[m] += 1 / len(winners)
            for m, rk in rank_with_ties(totals).items():
                ranks[m].append(rk)

        head = "| Model | " + " | ".join(f"{a.capitalize()} (/{ASPECT_MAX[a]})" for a in aspects)
        if len(aspects) > 1:
            head += f" | Combined (/{sum(ASPECT_MAX[a] for a in aspects)})"
        head += " | Mean /10 | Win rate | Mean rank |"
        out = [head, "|" + "---|" * (head.count('|') - 1)]
        rows = []
        for m in models:
            per_aspect = [mean(table[(iid, m)][a]['total'] for iid in incident_ids) for a in aspects]
            per_dim = [v for iid in incident_ids for a in aspects for v in table[(iid, m)][a]['scores'].values()]
            rows.append((m, per_aspect, sum(per_aspect), mean(per_dim),
                         100 * wins[m] / len(incident_ids), mean(ranks[m])))
        for m, per_aspect, combined, per10, win, rk in sorted(rows, key=lambda x: -x[2]):
            row = f"| {m} | " + " | ".join(f"{v:.2f}" for v in per_aspect)
            if len(aspects) > 1:
                row += f" | {combined:.2f}"
            row += f" | {per10:.2f} | {win:.1f}% | {rk:.2f} |"
            out.append(row)
        return out

    lines.append("## Overall\n")
    lines += overall_table(complete)
    lines.append("")

    for a in aspects:
        dims = list(next(r for r in records if r['aspect'] == a)['scores'])
        lines.append(f"## {a.capitalize()} — per criterion (mean, 1-10)\n")
        lines.append("| Model | " + " | ".join(dims) + " | Total |")
        lines.append("|" + "---|" * (len(dims) + 2))
        rows = [(m, [mean(table[(iid, m)][a]['scores'][d] for iid in complete) for d in dims]) for m in models]
        for m, vals in sorted(rows, key=lambda x: -sum(x[1])):
            lines.append(f"| {m} | " + " | ".join(f"{v:.2f}" for v in vals) + f" | {sum(vals):.2f} |")
        lines.append("")

    for cat in sorted(by_cat):
        ids = [iid for iid in complete if category[iid] == cat]
        lines.append(f"## {cat} incidents ({len(ids)})\n")
        lines += overall_table(ids)
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description='Analyze pointwise LLM-as-judge results')
    parser.add_argument('results', help='JSONL written by evaluate_pointwise.py')
    parser.add_argument('--models', default=None, help='Comma-separated model labels to compare (default: all)')
    parser.add_argument('--judge', default=None, help='Judge to select if the file mixes judges')
    parser.add_argument('--rubric', default=None, help='Rubric version to select if the file mixes versions')
    parser.add_argument('--no-format-penalty', action='store_true',
                        help='Report raw judge scores for summary (no penalty for unfilled template text)')
    parser.add_argument('--output', '-o', default=None, help='Markdown report path (default: print)')
    args = parser.parse_args()

    models = [m.strip() for m in args.models.split(',')] if args.models else None
    penalty = not args.no_format_penalty
    report = analyze(load(args.results, args.judge, args.rubric, penalty), models, penalty)
    if args.output:
        with open(args.output, 'w') as f:
            f.write(report + "\n")
        print(f"Report written to {args.output}")
    else:
        print(report)


if __name__ == '__main__':
    main()
