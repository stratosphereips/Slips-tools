# Pointwise LLM-as-Judge Results

- **Judge:** `gpt-oss-120b` (rubric `pointwise-v2`, temperature 0)
- **Aspects:** summary
- **Incidents compared:** 47 (all 9 models judged on every aspect)
- **Categories:** Malware 45, Normal 2
- **Format penalty:** 5 summaries left template text unfilled (severity_assessment = 1; template text in an event line also caps evidence_coverage and translation_clarity at 3)
- **Empty answers** (scored 1 on every criterion without a judge call): 1

## Overall

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o-mini | 20.74 | 5.19 | 29.8% | 3.14 |
| GPT-4o | 19.53 | 4.88 | 27.7% | 3.83 |
| Qwen2.5 1.5B FT | 17.49 | 4.37 | 12.8% | 4.65 |
| Qwen3.5-0.8B FT | 17.38 | 4.35 | 4.3% | 4.50 |
| Qwen3-0.6B FT | 16.85 | 4.21 | 1.1% | 4.99 |
| Qwen3-0.6B | 16.64 | 4.16 | 9.6% | 4.82 |
| Qwen3.5-0.8B | 15.96 | 3.99 | 12.8% | 5.19 |
| Qwen2.5 3B | 13.19 | 3.30 | 2.1% | 6.43 |
| Qwen2.5 1.5B | 11.19 | 2.80 | 0.0% | 7.46 |

## Summary — per criterion (mean, 1-10)

| Model | evidence_coverage | severity_assessment | grouping_conciseness | translation_clarity | Total |
|---|---|---|---|---|---|
| GPT-4o-mini | 3.00 | 3.96 | 6.13 | 7.66 | 20.74 |
| GPT-4o | 3.21 | 3.98 | 5.66 | 6.68 | 19.53 |
| Qwen2.5 1.5B FT | 2.79 | 3.49 | 5.09 | 6.13 | 17.49 |
| Qwen3.5-0.8B FT | 2.57 | 3.49 | 4.94 | 6.38 | 17.38 |
| Qwen3-0.6B FT | 2.98 | 3.32 | 4.72 | 5.83 | 16.85 |
| Qwen3-0.6B | 4.70 | 2.96 | 4.51 | 4.47 | 16.64 |
| Qwen3.5-0.8B | 5.09 | 3.11 | 3.96 | 3.81 | 15.96 |
| Qwen2.5 3B | 2.15 | 2.34 | 3.89 | 4.81 | 13.19 |
| Qwen2.5 1.5B | 1.98 | 1.91 | 3.47 | 3.83 | 11.19 |

## Malware incidents (45)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o-mini | 20.82 | 5.21 | 31.1% | 3.12 |
| GPT-4o | 19.04 | 4.76 | 24.4% | 3.96 |
| Qwen2.5 1.5B FT | 17.89 | 4.47 | 13.3% | 4.49 |
| Qwen3.5-0.8B FT | 17.53 | 4.38 | 4.4% | 4.50 |
| Qwen3-0.6B FT | 17.22 | 4.31 | 1.1% | 4.83 |
| Qwen3-0.6B | 16.91 | 4.23 | 10.0% | 4.76 |
| Qwen3.5-0.8B | 16.22 | 4.06 | 13.3% | 5.12 |
| Qwen2.5 3B | 12.91 | 3.23 | 2.2% | 6.60 |
| Qwen2.5 1.5B | 11.00 | 2.75 | 0.0% | 7.62 |

## Normal incidents (2)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o | 30.50 | 7.62 | 100.0% | 1.00 |
| Qwen2.5 3B | 19.50 | 4.88 | 0.0% | 2.50 |
| GPT-4o-mini | 19.00 | 4.75 | 0.0% | 3.50 |
| Qwen2.5 1.5B | 15.50 | 3.88 | 0.0% | 3.75 |
| Qwen3.5-0.8B FT | 14.00 | 3.50 | 0.0% | 4.50 |
| Qwen3-0.6B | 10.50 | 2.62 | 0.0% | 6.25 |
| Qwen3.5-0.8B | 10.00 | 2.50 | 0.0% | 6.75 |
| Qwen2.5 1.5B FT | 8.50 | 2.12 | 0.0% | 8.25 |
| Qwen3-0.6B FT | 8.50 | 2.12 | 0.0% | 8.50 |

