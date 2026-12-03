# Pointwise LLM-as-Judge Results

- **Judge:** `gpt-oss-120b` (rubric `pointwise-v1`, temperature 0)
- **Aspects:** summary
- **Incidents compared:** 47 (all 9 models judged on every aspect)
- **Categories:** Malware 45, Normal 2
- **Empty answers** (scored 1 on every criterion without a judge call): 1

## Overall

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| Qwen3.5-0.8B | 24.60 | 6.15 | 56.4% | 2.60 |
| Qwen3-0.6B | 21.11 | 5.28 | 22.0% | 3.57 |
| GPT-4o-mini | 17.77 | 4.44 | 2.1% | 4.19 |
| GPT-4o | 16.85 | 4.21 | 6.4% | 4.53 |
| Qwen3-0.6B FT | 15.87 | 3.97 | 8.2% | 5.14 |
| Qwen3.5-0.8B FT | 15.49 | 3.87 | 2.1% | 5.09 |
| Qwen2.5 1.5B FT | 14.98 | 3.74 | 2.1% | 5.49 |
| Qwen2.5 3B | 12.51 | 3.13 | 0.7% | 6.79 |
| Qwen2.5 1.5B | 11.28 | 2.82 | 0.0% | 7.61 |

## Summary — per criterion (mean, 1-10)

| Model | evidence_coverage | severity_assessment | grouping_conciseness | clarity | Total |
|---|---|---|---|---|---|
| Qwen3.5-0.8B | 4.94 | 6.66 | 6.17 | 6.83 | 24.60 |
| Qwen3-0.6B | 4.40 | 4.47 | 5.66 | 6.57 | 21.11 |
| GPT-4o-mini | 2.36 | 2.91 | 4.89 | 7.60 | 17.77 |
| GPT-4o | 2.57 | 2.77 | 4.81 | 6.70 | 16.85 |
| Qwen3-0.6B FT | 2.43 | 3.17 | 4.19 | 6.09 | 15.87 |
| Qwen3.5-0.8B FT | 2.38 | 2.70 | 4.02 | 6.38 | 15.49 |
| Qwen2.5 1.5B FT | 2.28 | 2.77 | 3.96 | 5.98 | 14.98 |
| Qwen2.5 3B | 1.96 | 2.13 | 3.40 | 5.02 | 12.51 |
| Qwen2.5 1.5B | 1.91 | 1.91 | 3.13 | 4.32 | 11.28 |

## Malware incidents (45)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| Qwen3.5-0.8B | 24.51 | 6.13 | 56.7% | 2.64 |
| Qwen3-0.6B | 21.22 | 5.31 | 23.0% | 3.53 |
| GPT-4o-mini | 17.64 | 4.41 | 2.2% | 4.23 |
| GPT-4o | 16.47 | 4.12 | 4.4% | 4.63 |
| Qwen3-0.6B FT | 16.16 | 4.04 | 8.5% | 5.01 |
| Qwen3.5-0.8B FT | 15.51 | 3.88 | 2.2% | 5.07 |
| Qwen2.5 1.5B FT | 15.27 | 3.82 | 2.2% | 5.34 |
| Qwen2.5 3B | 12.29 | 3.07 | 0.7% | 6.89 |
| Qwen2.5 1.5B | 11.29 | 2.82 | 0.0% | 7.64 |

## Normal incidents (2)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| Qwen3.5-0.8B | 26.50 | 6.62 | 50.0% | 1.50 |
| GPT-4o | 25.50 | 6.38 | 50.0% | 2.25 |
| GPT-4o-mini | 20.50 | 5.12 | 0.0% | 3.25 |
| Qwen3-0.6B | 18.50 | 4.62 | 0.0% | 4.50 |
| Qwen2.5 3B | 17.50 | 4.38 | 0.0% | 4.50 |
| Qwen3.5-0.8B FT | 15.00 | 3.75 | 0.0% | 5.50 |
| Qwen2.5 1.5B | 11.00 | 2.75 | 0.0% | 6.75 |
| Qwen3-0.6B FT | 9.50 | 2.38 | 0.0% | 8.00 |
| Qwen2.5 1.5B FT | 8.50 | 2.12 | 0.0% | 8.75 |

