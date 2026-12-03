# Pointwise LLM-as-Judge Results

- **Judge:** `gpt-oss-120b` (rubric `pointwise-v1`, temperature 0)
- **Aspects:** summary
- **Incidents compared:** 47 (all 5 models judged on every aspect)
- **Categories:** Malware 45, Normal 2
- **Empty answers** (scored 1 on every criterion without a judge call): 1

## Overall

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o-mini | 17.77 | 4.44 | 33.7% | 1.95 |
| GPT-4o | 16.85 | 4.21 | 36.9% | 2.29 |
| Qwen2.5 1.5B FT | 14.98 | 3.74 | 20.9% | 2.89 |
| Qwen2.5 3B | 12.51 | 3.13 | 7.4% | 3.65 |
| Qwen2.5 1.5B | 11.28 | 2.82 | 1.1% | 4.22 |

## Summary — per criterion (mean, 1-10)

| Model | evidence_coverage | severity_assessment | grouping_conciseness | clarity | Total |
|---|---|---|---|---|---|
| GPT-4o-mini | 2.36 | 2.91 | 4.89 | 7.60 | 17.77 |
| GPT-4o | 2.57 | 2.77 | 4.81 | 6.70 | 16.85 |
| Qwen2.5 1.5B FT | 2.28 | 2.77 | 3.96 | 5.98 | 14.98 |
| Qwen2.5 3B | 1.96 | 2.13 | 3.40 | 5.02 | 12.51 |
| Qwen2.5 1.5B | 1.91 | 1.91 | 3.13 | 4.32 | 11.28 |

## Malware incidents (45)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o-mini | 17.64 | 4.41 | 34.1% | 1.96 |
| GPT-4o | 16.47 | 4.12 | 35.2% | 2.33 |
| Qwen2.5 1.5B FT | 15.27 | 3.82 | 21.9% | 2.80 |
| Qwen2.5 3B | 12.29 | 3.07 | 7.8% | 3.68 |
| Qwen2.5 1.5B | 11.29 | 2.82 | 1.1% | 4.23 |

## Normal incidents (2)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o | 25.50 | 6.38 | 75.0% | 1.25 |
| GPT-4o-mini | 20.50 | 5.12 | 25.0% | 1.75 |
| Qwen2.5 3B | 17.50 | 4.38 | 0.0% | 3.00 |
| Qwen2.5 1.5B | 11.00 | 2.75 | 0.0% | 4.00 |
| Qwen2.5 1.5B FT | 8.50 | 2.12 | 0.0% | 5.00 |

