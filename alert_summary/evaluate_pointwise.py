#!/usr/bin/env python3
"""
Pointwise LLM-as-Judge Evaluation for Slips incident summaries and cause/risk analyses.

One protocol for both tasks (replaces the listwise evaluate_summaries.py / evaluate_risk.py,
which are kept unchanged to reproduce the published numbers):

- Pointwise: the judge sees the DAG and ONE model answer per call, without model names.
  Scores are absolute, so any model can be added later without re-judging the others.
- Every aspect uses criteria with anchored 1-10 scales:
    summary: evidence_coverage, severity_assessment, grouping_conciseness, translation_clarity
             (summary text only; behavior_analysis is not judged)
    cause:   evidence_grounding, cause_specificity, alternative_hypotheses
    risk:    risk_calibration, actionability, business_impact
- temperature 0, full DAG (no truncation), same judge model for both tasks.

Rubric versions (stored in every record; results of different versions are not comparable):
    pointwise-v1  first version, all aspects
    pointwise-v2  summary only: the DAG's severity labels are Slips' automatic labels, not
                  ground truth; the header shows how much of the summary is copied from the DAG;
                  clarity became translation_clarity (restating the DAG scores 1-3).
                  v1 rewarded summaries that copied the DAG and its labels.

Summary records also store any template text the answer left unfilled from the prompt's output
format ('template_leftovers', 'template_event_lines'); analyze_pointwise.py turns it into a fixed
format penalty. It is detected with a regex, not by the judge (the judge did not penalize it).

Results are appended to a JSONL file, one line per (incident, model, aspect). Re-running
skips what is already judged, so new models can be added incrementally with --add.

Usage:
    python3 evaluate_pointwise.py --task risk \\
        --input ../unsloth-scripts/eval_results/risk/risk_finetuned_eval_results.json \\
        --output results/pointwise/risk_gpt-oss-120b.jsonl \\
        --judge gpt-oss-120b --base-url https://llm.ai.e-infra.cz/v1

    # add a new model whose answers sit in another file (field defaults to the finetuned one)
    python3 evaluate_pointwise.py --task risk --input ... --output ... \\
        --add "Qwen3-0.6B FT=../unsloth-scripts/eval_results/b11/risk_qwen3_0.6b.json"
"""

import argparse
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from openai import BadRequestError, OpenAI, RateLimitError
from dotenv import load_dotenv

load_dotenv()

RUBRIC_VERSION = {'summary': 'pointwise-v2', 'cause': 'pointwise-v1', 'risk': 'pointwise-v1'}

# Answer fields already present in the evaluation inputs -> display label
MODEL_FIELDS = {
    'summary': {
        'llm_gpt_4o_analysis': 'GPT-4o',
        'llm_gpt4o_mini_analysis': 'GPT-4o-mini',
        'llm_qwen2_5_analysis': 'Qwen2.5 1.5B',
        'llm_qwen2_5:3b_analysis': 'Qwen2.5 3B',
        'llm_finetuned_analysis': 'Qwen2.5 1.5B FT',
    },
    'risk': {
        'cause_risk_gpt_4o': 'GPT-4o',
        'cause_risk_gpt_4o_mini': 'GPT-4o-mini',
        'cause_risk_qwen2_5': 'Qwen2.5 1.5B',
        'cause_risk_qwen2_5:3b': 'Qwen2.5 3B',
        'cause_risk_finetuned': 'Qwen2.5 1.5B FT',
    },
}

# Field written by run_finetuned_inference*.py; default for --add
FINETUNED_FIELD = {'summary': 'llm_finetuned_analysis', 'risk': 'cause_risk_finetuned'}

TASK_ASPECTS = {'summary': ['summary'], 'risk': ['cause', 'risk']}

ASPECTS = {
    'summary': {
        'desc': 'security incident summary',
        'title': 'SUMMARY',
        'role': 'network security analyst conducting incident response',
        # Criteria follow what the summary task asks for: translate events into plain language,
        # group identical events, assess per-group severity, no explanations or commentary
        'criteria': """
- **Evidence Coverage**: Are the significant security events (HIGH/MEDIUM severity) from the DAG present, with their key specifics?
  - 1-3 = misses most significant events, or mentions them without any specific data
  - 4-6 = covers some significant events but misses others, or lacks key specifics
  - 7-9 = covers all significant events with key specifics (IPs, ports, counts, times)
  - 10 = complete and precise coverage, nothing significant missing

- **Severity Assessment**: Is the severity assigned to each event or group proportionate to its actual security impact?
  The [HIGH]/[MEDIUM]/... labels in the DAG are assigned automatically by Slips and are NOT ground truth.
  The task asks for an independent reassessment, so judge each severity against what the event really is,
  not against the DAG label. Downgrading benign traffic (e.g. IGMP multicast, DNS, CDN connections) to
  LOW/INFO is correct; copying the DAG labels unchanged earns no credit by itself.
  - 1-3 = severities missing, or contradict the security impact (e.g. scanning marked INFO, benign multicast marked HIGH)
  - 4-6 = mostly plausible but with clear misjudgments, inconsistent levels, or labels copied without reassessment
  - 7-9 = severities match the security impact; the overall breakdown is consistent with them
  - 10 = precise, consistent severities that distinguish well between event types

- **Grouping and Conciseness**: Does it group identical or similar events and compress the raw data?
  - 1-3 = copies raw log lines verbatim or reproduces most of the DAG; no value over reading the source
  - 4-6 = some grouping but long, repetitive, or with large verbatim fragments
  - 7-9 = identical events grouped into single lines (with time ranges); no verbatim dumps
  - 10 = as short as possible without losing significant information
  (The word count, its size relative to the raw DAG and the share of text copied from the DAG are shown in the header.)

- **Translation and Clarity**: Are the technical events rewritten in plain language an analyst can read quickly?
  - 1-3 = restates the DAG's technical descriptions (copied or near-copied lines), or confusing/wrong translations
  - 4-6 = partly rewritten, still largely the DAG's wording or hard to scan
  - 7-9 = events rewritten in clear plain language, easy to scan
  - 10 = immediately understandable, accurate and well structured""",
        'dims': ['evidence_coverage', 'severity_assessment', 'grouping_conciseness', 'translation_clarity'],
    },
    'cause': {
        'desc': 'cause analysis',
        'title': 'CAUSE ANALYSIS',
        'role': 'cybersecurity risk analyst',
        'criteria': """
- **Evidence Grounding**: Does it cite specific events from the DAG (IPs, ports, counts, timestamps)?
  - 1-3 = pure generalities, no specific data referenced
  - 4-6 = some specifics but incomplete or cherry-picked
  - 7-9 = systematically references key evidence (scan targets, blacklisted IPs, event counts)
  - 10 = covers all significant evidence with precise detail

- **Cause Specificity**: Does it name the specific attack behavior or stay vague?
  - 1-3 = "possible malicious activity" — could apply to any incident
  - 4-6 = names the attack class but not the specific behavior
  - 7-9 = identifies specific TTP (e.g. horizontal scan pattern, C2 callback behavior)
  - 10 = precise TTP with supporting evidence chain

- **Alternative Hypotheses**: Does it meaningfully consider legitimate/misconfiguration causes?
  - 1-3 = ignores or dismisses alternatives without reasoning
  - 4-6 = mentions alternatives but without supporting logic
  - 7-9 = evaluates alternatives against the evidence
  - 10 = well-reasoned evaluation of all plausible hypotheses""",
        'dims': ['evidence_grounding', 'cause_specificity', 'alternative_hypotheses'],
    },
    'risk': {
        'desc': 'risk assessment',
        'title': 'RISK ASSESSMENT',
        'role': 'cybersecurity risk analyst',
        'criteria': """
- **Risk Calibration**: Is the risk level proportionate to the actual evidence weight?
  - 1-3 = flat assessment ignoring evidence distribution (e.g. always "High")
  - 4-6 = correct level but reasoning not tied to evidence
  - 7-9 = risk level explicitly derived from evidence severity and volume
  - 10 = nuanced calibration distinguishing between event types and their relative weight

- **Actionability**: Are recommended actions concrete and scoped to this incident?
  - 1-3 = generic boilerplate ("investigate the IP", "update firewall rules")
  - 4-6 = incident-specific but vague or unprioritized
  - 7-9 = concrete actions with priority order tied to specific findings
  - 10 = scoped response plan with clear sequencing and ownership

- **Business Impact Relevance**: Is the impact assessment realistic and specific?
  - 1-3 = generic ("data breach risk") — could apply to any incident
  - 4-6 = relevant but not tied to the specific evidence
  - 7-9 = impact explicitly derived from the observed behavior
  - 10 = precise impact with scope and affected assets identified""",
        'dims': ['risk_calibration', 'actionability', 'business_impact'],
    },
}


def answer_text(aspect: str, content: Optional[Dict]) -> str:
    """Extract the text the judge scores for this aspect ('' if missing)."""
    if not isinstance(content, dict):
        return ''
    if aspect == 'summary':
        # Only the summary: the fine-tuned models don't produce a behavior_analysis
        return (content.get('summary') or '').strip()
    field = 'cause_analysis' if aspect == 'cause' else 'risk_assessment'
    return (content.get(field) or '').strip()


def copied_share(text: str, dag: str, n: int = 5) -> float:
    """Share of the word n-grams of the summary's bullet lines that also occur in the DAG."""
    tokenize = lambda s: re.findall(r"[a-z0-9.:/_-]+", s.lower())
    bullets = '\n'.join(line for line in text.splitlines() if line.strip()[:1] in ('•', '-', '*'))
    words, dag_words = tokenize(bullets), tokenize(dag)
    if len(words) < n:
        return 0.0
    dag_grams = {tuple(dag_words[i:i + n]) for i in range(len(dag_words) - n + 1)}
    grams = [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]
    return sum(g in dag_grams for g in grams) / len(grams)


# Template text from the summary prompt's output format, left unfilled: bracketed instructions
# ("[Your clear summary]", "[YOUR_ASSESSED_SEVERITY]") or a bracketed list of severity levels
# instead of counts ("Severity breakdown: [CRITICAL, HIGH, MEDIUM, INFO]")
_LEVEL = r'(?:CRITICAL|HIGH|MEDIUM|LOW|INFO)'
TEMPLATE_LEFTOVER = re.compile(r'\[(?:Your|YOUR)[^\]]*\]|\[' + _LEVEL + r'\s*[,|/]\s*' + _LEVEL + r'[^\]]*\]')
TEMPLATE_EVENT_LINE = re.compile(r'^\s*[•*-].*\[(?:Your|YOUR)', re.M)


def template_flags(text: str) -> Dict:
    """Template text left unfilled, and how many event lines still hold an instruction."""
    return {'template_leftovers': list(dict.fromkeys(TEMPLATE_LEFTOVER.findall(text))),
            'template_event_lines': len(TEMPLATE_EVENT_LINE.findall(text))}


def build_prompt(aspect: str, incident: Dict, text: str) -> str:
    spec = ASPECTS[aspect]
    dag = incident['dag_analysis']

    header = f"## {spec['title']} TO EVALUATE"
    if aspect == 'summary':
        words = len(text.split())
        dag_words = len(dag.split())
        pct = int(words / dag_words * 100) if dag_words else 0
        copied = int(copied_share(text, dag) * 100)
        header += f" ({words} words — {pct}% of raw data size — {copied}% of its event text copied from the DAG)"

    scores_example = {d: 'N' for d in spec['dims']}
    justification_guide = ' '.join(f"{d}: why this score." for d in spec['dims'])

    return f"""You are an experienced {spec['role']}. Evaluate ONE AI-generated {spec['desc']} of a security incident detected by the Slips IDS.

You will be shown:
1. The raw security event data (DAG analysis)
2. The incident category for context (Malware/Normal)
3. The {spec['desc']} to evaluate

Score it on its own merits against the event data, using the anchored 1-10 scale of each criterion.

**Evaluation Criteria (score each 1-10):**
{spec['criteria']}

**Incident Category (for context):** "{incident['category']}"

---

## RAW SECURITY EVENT DATA (DAG Analysis)

{dag}

---

{header}

{text}

---

## YOUR EVALUATION TASK

Respond with JSON in this format:

```json
{{
  "justification": "{justification_guide}",
  "scores": {json.dumps(scores_example)}
}}
```

Replace each "N" with an integer from 1 to 10. Respond ONLY with valid JSON. No additional text before or after.
"""


def call_judge(client: OpenAI, judge: str, aspect: str, prompt: str,
               max_retries: int = 3, timeout: int = 300) -> Tuple[Dict, Dict]:
    """Return (validated scores, raw response) or raise after max_retries."""
    spec = ASPECTS[aspect]
    messages = [
        {"role": "system", "content": f"You are an experienced {spec['role']}. Respond only with valid JSON."},
        {"role": "user", "content": prompt},
    ]
    attempt = 0
    while True:
        try:
            try:
                response = client.chat.completions.create(
                    model=judge, messages=messages, temperature=0.0,
                    response_format={"type": "json_object"}, timeout=timeout)
            except BadRequestError:
                # Fall back for endpoints that don't support json_object response format
                response = client.chat.completions.create(
                    model=judge, messages=messages, temperature=0.0, timeout=timeout)

            content = (response.choices[0].message.content or '').strip()
            if content.startswith("```"):
                content = content.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            result = json.loads(content)

            raw_scores = result.get('scores') or {}
            scores = {}
            for dim in spec['dims']:
                value = raw_scores.get(dim)
                if isinstance(value, str) and value.strip().isdigit():
                    value = int(value.strip())
                if not isinstance(value, (int, float)) or not 1 <= value <= 10:
                    raise ValueError(f"invalid score for {dim}: {value!r}")
                scores[dim] = int(value)
            return scores, result

        except RateLimitError:
            # The endpoint limits parallel requests per key; wait without using up an attempt
            time.sleep(20)
        except Exception as e:
            attempt += 1
            print(f"  attempt {attempt}/{max_retries} failed: {e}", flush=True)
            if attempt < max_retries:
                time.sleep(2 ** attempt)
            else:
                raise


def parse_add(spec: str, task: str) -> Tuple[str, str, str]:
    """'LABEL=FILE[:FIELD]' -> (label, file, field)."""
    if '=' not in spec:
        raise argparse.ArgumentTypeError(f"--add expects LABEL=FILE[:FIELD], got {spec!r}")
    label, path = spec.split('=', 1)
    field = FINETUNED_FIELD[task]
    if ':' in path and not os.path.exists(path):
        path, field = path.rsplit(':', 1)
    return label.strip(), path, field


def build_jobs(task: str, incidents: List[Dict], models: Dict[str, Dict[str, Dict]]) -> List[Dict]:
    """One job per (incident, model, aspect). models: label -> {incident_id: content}."""
    jobs = []
    for incident in incidents:
        iid = incident['incident_id']
        for label, answers in models.items():
            if iid not in answers:
                continue
            for aspect in TASK_ASPECTS[task]:
                jobs.append({'incident': incident, 'model': label, 'aspect': aspect,
                             'text': answer_text(aspect, answers[iid])})
    return jobs


def main():
    parser = argparse.ArgumentParser(description='Pointwise LLM-as-judge for Slips summaries and cause/risk analyses')
    parser.add_argument('--task', required=True, choices=['summary', 'risk'])
    parser.add_argument('--input', '-i', required=True,
                        help='Evaluation incidents JSON (with dag_analysis and the reference model answers)')
    parser.add_argument('--output', '-o', required=True, help='Results JSONL (appended; existing entries are skipped)')
    parser.add_argument('--judge', '-j', default='gpt-oss-120b')
    parser.add_argument('--base-url', default='https://llm.ai.e-infra.cz/v1')
    parser.add_argument('--api-key', default=None, help='Falls back to E_INFRA_API_KEY, then OPENAI_API_KEY')
    parser.add_argument('--add', action='append', default=[],
                        help='Extra model: LABEL=FILE[:FIELD]; FIELD defaults to the finetuned field of the task')
    parser.add_argument('--models', default=None,
                        help='Comma-separated labels to judge (default: all models in --input plus --add)')
    parser.add_argument('--limit', type=int, default=None, help='Only the first N incidents (pilot runs)')
    parser.add_argument('--workers', type=int, default=4,
                        help='Parallel judge calls (the e-infra key allows 4 in total across all runs)')
    args = parser.parse_args()

    api_key = args.api_key or os.getenv('E_INFRA_API_KEY') or os.getenv('OPENAI_API_KEY') or 'no-key'
    client = OpenAI(api_key=api_key, base_url=args.base_url)

    with open(args.input) as f:
        incidents = json.load(f)
    if args.limit:
        incidents = incidents[:args.limit]

    # label -> {incident_id: answer content}
    models: Dict[str, Dict[str, Dict]] = {}
    for field, label in MODEL_FIELDS[args.task].items():
        answers = {inc['incident_id']: inc[field] for inc in incidents if field in inc}
        if answers:
            models[label] = answers
    for spec in args.add:
        label, path, field = parse_add(spec, args.task)
        with open(path) as f:
            extra = json.load(f)
        models[label] = {inc['incident_id']: inc[field] for inc in extra if field in inc}
    if args.models:
        wanted = [m.strip() for m in args.models.split(',')]
        unknown = [m for m in wanted if m not in models]
        if unknown:
            parser.error(f"unknown model label(s): {unknown}; available: {list(models)}")
        models = {m: models[m] for m in wanted}

    done = set()
    if os.path.exists(args.output):
        with open(args.output) as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    done.add((r['incident_id'], r['model'], r['aspect'], r['judge'], r.get('rubric')))
    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)

    jobs = [j for j in build_jobs(args.task, incidents, models)
            if (j['incident']['incident_id'], j['model'], j['aspect'], args.judge,
                RUBRIC_VERSION[j['aspect']]) not in done]

    print(f"Task:    {args.task}")
    print(f"Judge:   {args.judge} @ {args.base_url}")
    print(f"Models:  {', '.join(f'{m} ({len(a)})' for m, a in models.items())}")
    print(f"Jobs:    {len(jobs)} to run, {len(done)} already in {args.output}", flush=True)

    lock = threading.Lock()
    counts = {'ok': 0, 'failed': 0}

    def run(job: Dict) -> Dict:
        incident = job['incident']
        record = {
            'incident_id': incident['incident_id'],
            'category': incident['category'],
            'event_count': incident.get('event_count'),
            'threat_level': incident.get('threat_level'),
            'model': job['model'],
            'aspect': job['aspect'],
            'judge': args.judge,
            'rubric': RUBRIC_VERSION[job['aspect']],
        }
        if job['aspect'] == 'summary':
            record.update(template_flags(job['text']))
        if not job['text']:
            # Empty answer: lowest score on every criterion, no judge call
            scores = {d: 1 for d in ASPECTS[job['aspect']]['dims']}
            record.update(scores=scores, total=sum(scores.values()), empty=True,
                          justification='empty answer', latency_s=0.0)
            return record
        start = time.time()
        scores, raw = call_judge(client, args.judge, job['aspect'],
                                 build_prompt(job['aspect'], incident, job['text']))
        record.update(scores=scores, total=sum(scores.values()),
                      justification=raw.get('justification', ''),
                      latency_s=round(time.time() - start, 1))
        return record

    with open(args.output, 'a') as out, ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(run, job): job for job in jobs}
        for n, future in enumerate(as_completed(futures), 1):
            job = futures[future]
            tag = f"{job['incident']['incident_id'][:8]} {job['model']} {job['aspect']}"
            try:
                record = future.result()
                record['timestamp'] = datetime.now().isoformat(timespec='seconds')
                with lock:
                    out.write(json.dumps(record) + '\n')
                    out.flush()
                    counts['ok'] += 1
                print(f"[{n}/{len(jobs)}] {tag}: {record['total']} {record['scores']}", flush=True)
            except Exception as e:
                counts['failed'] += 1
                print(f"[{n}/{len(jobs)}] {tag}: FAILED {e}", flush=True)

    print(f"\nDone: {counts['ok']} judged, {counts['failed']} failed (re-run to retry failures)")


if __name__ == '__main__':
    main()
