# Pointwise LLM-as-Judge Results

- **Judge:** `gpt-oss-120b` (rubric `pointwise-v2`, temperature 0)
- **Aspects:** summary
- **Incidents compared:** 47 (all 27 models judged on every aspect)
- **Categories:** Malware 45, Normal 2
- **Format penalty:** 105 summaries left template text unfilled (severity_assessment = 1; template text in an event line also caps evidence_coverage and translation_clarity at 3)
- **Empty answers** (scored 1 on every criterion without a judge call): 1

## Overall

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o-mini | 20.74 | 5.19 | 11.3% | 8.59 |
| Qwen3-0.6B FT q5_k_m | 20.30 | 5.07 | 11.7% | 9.44 |
| Qwen3-0.6B FT q8_0 | 20.02 | 5.01 | 13.8% | 10.03 |
| GPT-4o | 19.53 | 4.88 | 14.9% | 11.02 |
| Qwen2.5 1.5B FT dq q8_0 | 19.02 | 4.76 | 7.1% | 10.74 |
| Qwen2.5 1.5B FT q8_0 (standard merge) | 18.19 | 4.55 | 0.0% | 11.97 |
| Qwen3.5-0.8B FT dq q8_0 | 17.91 | 4.48 | 2.1% | 11.89 |
| Qwen3.5-0.8B FT q4_k_m | 17.83 | 4.46 | 4.3% | 12.80 |
| Qwen3.5-0.8B FT dq q4_k_m | 17.81 | 4.45 | 4.3% | 12.78 |
| Qwen3.5-0.8B FT q8_0 | 17.62 | 4.40 | 6.4% | 13.27 |
| Qwen2.5 1.5B FT | 17.49 | 4.37 | 0.0% | 12.99 |
| Qwen2.5 1.5B FT dq q5_k_m | 17.45 | 4.36 | 2.1% | 12.80 |
| Qwen3.5-0.8B FT | 17.38 | 4.35 | 2.1% | 12.83 |
| Qwen3-0.6B FT | 16.85 | 4.21 | 0.0% | 14.54 |
| Qwen3.5-0.8B FT dq q5_k_m | 16.79 | 4.20 | 0.0% | 14.38 |
| Qwen2.5 1.5B FT q5_k_m (standard merge) | 16.79 | 4.20 | 2.1% | 14.01 |
| Qwen3-0.6B | 16.64 | 4.16 | 1.1% | 14.20 |
| Qwen3.5-0.8B FT q5_k_m | 16.11 | 4.03 | 2.1% | 15.27 |
| Qwen3-0.6B FT dq q8_0 | 16.11 | 4.03 | 0.0% | 15.62 |
| Qwen2.5 1.5B FT q4_k_m (standard merge) | 16.06 | 4.02 | 3.2% | 14.99 |
| Qwen3.5-0.8B | 15.96 | 3.99 | 6.4% | 15.31 |
| Qwen3-0.6B FT q4_k_m | 15.96 | 3.99 | 0.7% | 15.77 |
| Qwen2.5 1.5B FT dq q4_k_m | 15.77 | 3.94 | 2.1% | 15.02 |
| Qwen3-0.6B FT dq q5_k_m | 14.68 | 3.67 | 0.0% | 17.79 |
| Qwen3-0.6B FT dq q4_k_m | 13.83 | 3.46 | 2.1% | 18.59 |
| Qwen2.5 3B | 13.19 | 3.30 | 0.0% | 18.99 |
| Qwen2.5 1.5B | 11.19 | 2.80 | 0.0% | 22.39 |

## Summary — per criterion (mean, 1-10)

| Model | evidence_coverage | severity_assessment | grouping_conciseness | translation_clarity | Total |
|---|---|---|---|---|---|
| GPT-4o-mini | 3.00 | 3.96 | 6.13 | 7.66 | 20.74 |
| Qwen3-0.6B FT q5_k_m | 3.55 | 3.91 | 6.21 | 6.62 | 20.30 |
| Qwen3-0.6B FT q8_0 | 3.38 | 4.13 | 6.00 | 6.51 | 20.02 |
| GPT-4o | 3.21 | 3.98 | 5.66 | 6.68 | 19.53 |
| Qwen2.5 1.5B FT dq q8_0 | 2.81 | 3.55 | 5.66 | 7.00 | 19.02 |
| Qwen2.5 1.5B FT q8_0 (standard merge) | 2.77 | 3.26 | 5.38 | 6.79 | 18.19 |
| Qwen3.5-0.8B FT dq q8_0 | 2.70 | 3.23 | 5.06 | 6.91 | 17.91 |
| Qwen3.5-0.8B FT q4_k_m | 2.66 | 3.38 | 5.13 | 6.66 | 17.83 |
| Qwen3.5-0.8B FT dq q4_k_m | 2.87 | 3.60 | 4.94 | 6.40 | 17.81 |
| Qwen3.5-0.8B FT q8_0 | 2.87 | 3.66 | 4.87 | 6.21 | 17.62 |
| Qwen2.5 1.5B FT | 2.79 | 3.49 | 5.09 | 6.13 | 17.49 |
| Qwen2.5 1.5B FT dq q5_k_m | 2.49 | 3.11 | 5.34 | 6.51 | 17.45 |
| Qwen3.5-0.8B FT | 2.57 | 3.49 | 4.94 | 6.38 | 17.38 |
| Qwen3-0.6B FT | 2.98 | 3.32 | 4.72 | 5.83 | 16.85 |
| Qwen3.5-0.8B FT dq q5_k_m | 2.43 | 3.45 | 4.51 | 6.40 | 16.79 |
| Qwen2.5 1.5B FT q5_k_m (standard merge) | 2.45 | 2.91 | 5.02 | 6.40 | 16.79 |
| Qwen3-0.6B | 4.70 | 2.96 | 4.51 | 4.47 | 16.64 |
| Qwen3.5-0.8B FT q5_k_m | 2.62 | 3.47 | 4.19 | 5.83 | 16.11 |
| Qwen3-0.6B FT dq q8_0 | 3.49 | 1.21 | 5.34 | 6.06 | 16.11 |
| Qwen2.5 1.5B FT q4_k_m (standard merge) | 2.70 | 2.91 | 4.74 | 5.70 | 16.06 |
| Qwen3.5-0.8B | 5.09 | 3.11 | 3.96 | 3.81 | 15.96 |
| Qwen3-0.6B FT q4_k_m | 3.55 | 1.81 | 5.11 | 5.49 | 15.96 |
| Qwen2.5 1.5B FT dq q4_k_m | 2.38 | 2.57 | 4.55 | 6.26 | 15.77 |
| Qwen3-0.6B FT dq q5_k_m | 2.47 | 3.02 | 4.13 | 5.06 | 14.68 |
| Qwen3-0.6B FT dq q4_k_m | 2.49 | 2.32 | 4.17 | 4.85 | 13.83 |
| Qwen2.5 3B | 2.15 | 2.34 | 3.89 | 4.81 | 13.19 |
| Qwen2.5 1.5B | 1.98 | 1.91 | 3.47 | 3.83 | 11.19 |

## Malware incidents (45)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o-mini | 20.82 | 5.21 | 11.9% | 8.78 |
| Qwen3-0.6B FT q5_k_m | 20.73 | 5.18 | 12.2% | 9.09 |
| Qwen3-0.6B FT q8_0 | 20.56 | 5.14 | 14.4% | 9.39 |
| Qwen2.5 1.5B FT dq q8_0 | 19.31 | 4.83 | 7.4% | 10.77 |
| GPT-4o | 19.04 | 4.76 | 11.1% | 11.47 |
| Qwen2.5 1.5B FT q8_0 (standard merge) | 18.44 | 4.61 | 0.0% | 12.09 |
| Qwen3.5-0.8B FT dq q4_k_m | 18.22 | 4.56 | 4.4% | 12.36 |
| Qwen3.5-0.8B FT q4_k_m | 18.20 | 4.55 | 4.4% | 12.54 |
| Qwen3.5-0.8B FT dq q8_0 | 18.18 | 4.54 | 2.2% | 11.99 |
| Qwen3.5-0.8B FT q8_0 | 18.00 | 4.50 | 6.7% | 12.96 |
| Qwen2.5 1.5B FT | 17.89 | 4.47 | 0.0% | 12.66 |
| Qwen2.5 1.5B FT dq q5_k_m | 17.62 | 4.41 | 2.2% | 13.04 |
| Qwen3.5-0.8B FT | 17.53 | 4.38 | 2.2% | 13.10 |
| Qwen3-0.6B FT | 17.22 | 4.31 | 0.0% | 14.20 |
| Qwen3.5-0.8B FT dq q5_k_m | 17.11 | 4.28 | 0.0% | 14.27 |
| Qwen2.5 1.5B FT q5_k_m (standard merge) | 16.93 | 4.23 | 2.2% | 14.29 |
| Qwen3-0.6B | 16.91 | 4.23 | 1.1% | 14.19 |
| Qwen3-0.6B FT dq q8_0 | 16.44 | 4.11 | 0.0% | 15.32 |
| Qwen3.5-0.8B FT q5_k_m | 16.38 | 4.09 | 2.2% | 15.27 |
| Qwen2.5 1.5B FT q4_k_m (standard merge) | 16.31 | 4.08 | 3.3% | 15.06 |
| Qwen3-0.6B FT q4_k_m | 16.29 | 4.07 | 0.7% | 15.48 |
| Qwen3.5-0.8B | 16.22 | 4.06 | 6.7% | 15.31 |
| Qwen2.5 1.5B FT dq q4_k_m | 16.00 | 4.00 | 2.2% | 15.09 |
| Qwen3-0.6B FT dq q5_k_m | 14.93 | 3.73 | 0.0% | 17.66 |
| Qwen3-0.6B FT dq q4_k_m | 13.98 | 3.49 | 2.2% | 18.74 |
| Qwen2.5 3B | 12.91 | 3.23 | 0.0% | 19.72 |
| Qwen2.5 1.5B | 11.00 | 2.75 | 0.0% | 23.19 |

## Normal incidents (2)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o | 30.50 | 7.62 | 100.0% | 1.00 |
| Qwen2.5 3B | 19.50 | 4.88 | 0.0% | 2.50 |
| GPT-4o-mini | 19.00 | 4.75 | 0.0% | 4.25 |
| Qwen2.5 1.5B | 15.50 | 3.88 | 0.0% | 4.50 |
| Qwen3.5-0.8B FT | 14.00 | 3.50 | 0.0% | 6.75 |
| Qwen2.5 1.5B FT q5_k_m (standard merge) | 13.50 | 3.38 | 0.0% | 7.75 |
| Qwen2.5 1.5B FT dq q5_k_m | 13.50 | 3.38 | 0.0% | 7.25 |
| Qwen2.5 1.5B FT dq q8_0 | 12.50 | 3.12 | 0.0% | 10.25 |
| Qwen2.5 1.5B FT q8_0 (standard merge) | 12.50 | 3.12 | 0.0% | 9.25 |
| Qwen3.5-0.8B FT dq q8_0 | 12.00 | 3.00 | 0.0% | 9.75 |
| Qwen3-0.6B | 10.50 | 2.62 | 0.0% | 14.50 |
| Qwen3-0.6B FT q5_k_m | 10.50 | 2.62 | 0.0% | 17.25 |
| Qwen3-0.6B FT dq q4_k_m | 10.50 | 2.62 | 0.0% | 15.00 |
| Qwen2.5 1.5B FT q4_k_m (standard merge) | 10.50 | 2.62 | 0.0% | 13.50 |
| Qwen2.5 1.5B FT dq q4_k_m | 10.50 | 2.62 | 0.0% | 13.50 |
| Qwen3.5-0.8B | 10.00 | 2.50 | 0.0% | 15.25 |
| Qwen3.5-0.8B FT q5_k_m | 10.00 | 2.50 | 0.0% | 15.25 |
| Qwen3.5-0.8B FT q4_k_m | 9.50 | 2.38 | 0.0% | 18.50 |
| Qwen3.5-0.8B FT dq q5_k_m | 9.50 | 2.38 | 0.0% | 17.00 |
| Qwen3.5-0.8B FT q8_0 | 9.00 | 2.25 | 0.0% | 20.25 |
| Qwen3-0.6B FT dq q5_k_m | 9.00 | 2.25 | 0.0% | 20.75 |
| Qwen2.5 1.5B FT | 8.50 | 2.12 | 0.0% | 20.50 |
| Qwen3-0.6B FT | 8.50 | 2.12 | 0.0% | 22.25 |
| Qwen3-0.6B FT q4_k_m | 8.50 | 2.12 | 0.0% | 22.25 |
| Qwen3-0.6B FT dq q8_0 | 8.50 | 2.12 | 0.0% | 22.25 |
| Qwen3.5-0.8B FT dq q4_k_m | 8.50 | 2.12 | 0.0% | 22.25 |
| Qwen3-0.6B FT q8_0 | 8.00 | 2.00 | 0.0% | 24.50 |

